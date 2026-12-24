"""Audit a generator against the simplest one that works for its language.

A package's ``tests/plain.py`` holds ``plain(table)``, which returns a program
(the template, its slots in input order, where a program embeds its inputs), and
``ROUTES``: each optimization of the shipped generator by an attribute of the
generator module, or of a module beside it (``shared.build``), and its stand-in:
a constant's value, what a function returns, a function to call instead, or
``...`` for a program too long to win.  With every route off the generator has
to write ``plain``'s program, so an optimization nobody listed shows.

The report prices each route alone, then those under the bar together, on the 12
``benchmark`` tables at n=8, 10 and 12.  The bar: at least 10%
shorter by geometric mean, and at least two of the tables shorter.  Routes that
cover for each other all read 0, so drop one and price the rest again.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib
import json
import math
import signal
import sys
import tomllib
from collections.abc import Callable, Iterator, Mapping
from functools import cache
from multiprocessing import get_context
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

from source_units import source_units  # noqa: E402

import esolangs  # noqa: E402
from esolangs.generation.grid import grid_area  # noqa: E402
from esolangs.registry import LANGUAGES, resolve  # noqa: E402

#: A route is kept at this size ratio or less, on this many tables or more.
MOST, TABLES = 0.90, 2
ARITIES = (8, 10, 12)
#: CONTRIBUTING.md's canonical set, which ships at any saving.
CANONICAL = frozenset({"constants", "ignored inputs", "shared subtrees"})
#: Processor seconds a program may take without a route before it counts as lost.
SECONDS = 30


class _Unwinnable(str):
    """A program, or the template around one, that loses every race."""

    __slots__ = ()

    @property
    def source(self) -> str:
        """The text itself, as a template layout names it."""
        return self


#: Longer than any program, so a race never picks it.
UNWINNABLE = _Unwinnable("~" * 10**6)

type Routes = Mapping[str, tuple[str, object]]
type Sizes = dict[tuple[str, int], int]


def _hashed(kind: str, n: int, row: int) -> bytes:
    return hashlib.sha256(f"bench-v1:{kind}:{n}:{row}".encode()).digest()


@cache
def _few(n: int) -> frozenset[int]:
    rows = sorted(range(1 << n), key=lambda row: _hashed("sparse", n, row))
    return frozenset(rows[: max(2, (1 << n) // 16)])


def _selected(row: int, n: int) -> bool:
    """Return the parity of the data bits whose index ends in the address."""
    k = 1
    while 2 ** (k + 1) <= n - (k + 1):
        k += 1
    bits = f"{row:0{n}b}"
    return bits[k:][int(bits[:k], 2) :: 2**k].count("1") % 2 == 1


def _balanced(row: int, n: int) -> bool:
    depth = 0
    for bit in f"{row:0{n}b}":
        depth += 1 if bit == "1" else -1
        if depth < 0:
            return False
    return depth == n % 2


def benchmark(n: int) -> dict[str, str]:
    """Return the 12 fixed tables, for even ``n``.

    An agent that saw no file of this repository chose them (2026-12-24); do not
    edit the list to suit a change.
    """
    half = n // 2
    low = (1 << half) - 1
    rules: dict[str, Callable[[int], bool]] = {
        "parity": lambda row: row.bit_count() % 2 == 1,
        "majority": lambda row: 2 * row.bit_count() > n,
        "greater": lambda row: row >> half > row & low,
        "product_bit": lambda row: (row >> half) * (row & low) >> half - 1 & 1 == 1,
        "select": lambda row: _selected(row, n),
        "palindrome": lambda row: (bits := f"{row:0{n}b}") == bits[::-1],
        "div3": lambda row: row % 3 == 0,
        "run111": lambda row: "111" in f"{row:0{n}b}",
        "brackets": lambda row: _balanced(row, n),
        "prime": lambda row: (
            row > 1 and all(row % d for d in range(2, math.isqrt(row) + 1))
        ),
        "random": lambda row: _hashed("dense", n, row)[0] & 1 == 1,
        "sparse": lambda row: row in _few(n),
    }
    return {
        name: "".join("01"[rule(row)] for row in range(1 << n))
        for name, rule in rules.items()
    }


@contextlib.contextmanager
def switched_off(module: Any, name: str, value: object) -> Iterator[None]:
    """Replace ``name`` in ``module`` by its stand-in."""
    *path, last = name.split(".")
    owner = module
    for part in path:
        if not hasattr(owner, part):
            importlib.import_module(f"{module.__package__}.{part}")
            owner = sys.modules[f"{module.__package__}.{part}"]
        else:
            owner = getattr(owner, part)
    old = getattr(owner, last)
    value = UNWINNABLE if value is ... else value
    # A caller may add to the list it gets.
    wrap = callable(old) and not callable(value)
    setattr(owner, last, (lambda *_, **__: copy.copy(value)) if wrap else value)
    try:
        yield
    finally:
        setattr(owner, last, old)


def package(name: str, module: str) -> ModuleType:
    """Return a module of ``name``'s package."""
    interpreter = LANGUAGES[name].runtime.interpreter
    return importlib.import_module(f"esolangs.languages.{interpreter}.{module}")


@contextlib.contextmanager
def without(name: str, routes: Routes) -> Iterator[None]:
    """Switch every one of ``routes`` off."""
    module = package(name, "generator")
    with contextlib.ExitStack() as stack:
        for attribute, value in routes.values():
            stack.enter_context(switched_off(module, attribute, value))
        yield


def unlisted(name: str, tables: list[str]) -> list[str]:
    """Return the tables whose program, every route off, is not the plain one."""
    chosen = package(name, "tests.plain")
    with without(name, chosen.ROUTES):
        return [
            table
            for table in tables
            if str(esolangs.generate(name, table).source) != str(chosen.plain(table))
        ]


class _OutOfTime(BaseException):
    """Not an ``Exception``, which a generator's race may catch."""


def _expire(*_: object) -> None:
    raise _OutOfTime


def by_area(name: str) -> bool:
    """Say whether ``name``'s growth record counts cells, as every 2D one does."""
    folder = str(LANGUAGES[name].runtime.interpreter)
    record = ROOT / "src/esolangs/languages" / folder / "language.toml"
    scaling = tomllib.loads(record.read_text())["resource_evidence"]["scaling"]
    return bool(scaling["unit"] == "cells")


def measure(name: str, routes: Routes) -> Sizes:
    """Return the benchmark programs' sizes, ``routes`` off; those lost are left out."""
    area = by_area(name)
    found: Sizes = {}
    signal.signal(signal.SIGVTALRM, _expire)
    with without(name, routes):
        for n in ARITIES:
            for family, table in benchmark(n).items():
                signal.setitimer(signal.ITIMER_VIRTUAL, SECONDS)
                try:
                    source = esolangs.generate(name, table).source
                    if area and isinstance(source, str):
                        size = grid_area(source)
                    else:
                        size = source_units(source)
                    found[family, n] = size
                except _OutOfTime:
                    pass
                finally:
                    signal.setitimer(signal.ITIMER_VIRTUAL, 0)
    return found


def compare(on: Sizes, off: Sizes) -> tuple[float, int]:
    """Return the size ratio, and how many tables are shorter with the route."""
    logs: dict[str, float] = {}
    for key in on.keys() & off.keys():
        logs[key[0]] = logs.get(key[0], 0.0) + math.log(on[key] / off[key])
    ratio = math.exp(sum(logs.values()) / max(len(on.keys() & off.keys()), 1))
    return ratio, sum(log < -1e-9 for log in logs.values())


def clears(on: Sizes, off: Sizes) -> bool:
    """Say whether a route is worth keeping: by size, or no program without it."""
    ratio, shorter = compare(on, off)
    return bool(on.keys() - off.keys()) or (ratio <= MOST and shorter >= TABLES)


def _job(job: tuple[str, str, tuple[str, ...]]) -> tuple[str, str, Sizes | str]:
    """Price one entry in a process of its own: a cache would hide the route."""
    name, label, off = job
    routes = package(name, "tests.plain").ROUTES
    try:
        return name, label, measure(name, {route: routes[route] for route in off})
    except Exception as exc:
        return name, label, repr(exc)[:90]


def price(names: list[str], jobs: int) -> dict[str, dict[str, Sizes | str]]:
    """Return each language's sizes by route switched off, ``""`` for none."""
    found: dict[str, dict[str, Sizes | str]] = {name: {} for name in names}
    with get_context("spawn").Pool(jobs, maxtasksperchild=1) as pool:

        def run(work: list[tuple[str, str, tuple[str, ...]]]) -> None:
            for name, label, sizes in pool.imap_unordered(_job, work):
                found[name][label] = sizes

        run(
            [
                (name, route, (route,) if route else ())
                for name in names
                for route in ("", *package(name, "tests.plain").ROUTES)
            ]
        )
        together = []
        for name, by_route in found.items():
            on = by_route[""]
            under = tuple(
                route
                for route, off in by_route.items()
                if isinstance(on, dict) and isinstance(off, dict)
                if route and route not in CANONICAL
                if not clears(on, off)
            )
            if len(under) > 1:
                together.append((name, f"these {len(under)} together", under))
        run(together)
    return found


def answer(
    name: str, plain: Callable[[str], str] | None, table: str, bits: list[int]
) -> str:
    """Return what the plain program, or the shipped one, prints for ``bits``."""
    language = esolangs.Language(name)
    shipped = esolangs.generate(name, table)
    program: Any = shipped if plain is None else plain(table)
    if isinstance(shipped, esolangs.TemplateArtifact):
        if plain is None:
            program = shipped.bind(bits).program
        else:
            # An input the shipped program ignores may be written alike for both.
            pair = next(two for two in shipped.bindings.setters if two[0] != two[1])
            for bit in bits:
                slot = shipped.bindings.char * len(pair[bit])
                program = program.replace(slot, pair[bit], 1)
        stdin = ""
    else:
        stdin = esolangs.encode_inputs(name, bits, truth_table=table)
    output = language.run(program, stdin=stdin).observation.output
    # A failed run prints nothing, which has no answer to read.
    with contextlib.suppress(esolangs.ProgramError):
        return esolangs.read_answer(name, output)
    return ""


def main(argv: list[str] | None = None) -> int:
    """Price each language named; exit 1 if a route is unlisted or under the bar."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("language", nargs="+")
    parser.add_argument("--jobs", type=int, default=2, help="processes at a time")
    parser.add_argument("--json", type=Path, help="also write the sizes here")
    args = parser.parse_args(argv)
    try:
        names = [resolve(language) for language in args.language]
    except ValueError as exc:
        parser.error(str(exc))
    bad = False
    found = price(names, args.jobs)
    for name, by_route in found.items():
        on = by_route.pop("")
        print(name)
        for route, off in by_route.items():
            if isinstance(on, str) or isinstance(off, str):
                print(f"  {route:32} ERROR {off if isinstance(off, str) else on}")
                bad = True
                continue
            ratio, shorter = compare(on, off)
            kept = route in CANONICAL or clears(on, off)
            bad |= not kept
            lost = len(on.keys() - off.keys())
            print(
                f"  {route:32} {ratio:.3f}, {shorter:2} tables shorter"
                + f", {lost} programs lost" * bool(lost)
                + ("" if kept else ": UNDER THE BAR")
            )
        tables = [f"{i:0{1 << n}b}" for n in (1, 2) for i in range(1 << (1 << n))]
        try:
            other = unlisted(name, tables)
        except Exception as exc:
            print(f"  every route off: ERROR {exc!r:.90}")
            bad = True
            continue
        if other:
            print(f"  every route off, NOT PLAIN on {len(other)} of {len(tables)}")
            bad = True
    if args.json:
        rows = [
            [name, route, *key, size]
            for name, by_route in found.items()
            for route, sizes in by_route.items()
            if isinstance(sizes, dict)
            for key, size in sizes.items()
        ]
        args.json.write_text("\n".join(map(json.dumps, rows)) + "\n")
    return int(bad)


if __name__ == "__main__":
    raise SystemExit(main())
