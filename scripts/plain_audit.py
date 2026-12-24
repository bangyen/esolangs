"""Audit a generator against the simplest one that works for its language.

A package opts in with ``tests/plain.py``: ``plain(table)`` returns a program,
and ``ROUTES`` names the shipped generator's optimizations, each by an
attribute of the generator module, or of a module beside it (``shared.build``),
and what replaces it: what a function returns, or a constant's value.  A
function mapped to ``None`` that has to return a program returns one too long to
win.  Where a program embeds its inputs, ``plain`` returns the template, its
slots in input order.

The report gives the shipped programs' size against the plain ones', then what
each optimization saves when it alone is switched off: on random tables, on its
best named table and balanced.  Two that cover for each other both read 0, so
those under CONTRIBUTING.md's bar are also switched off together.  Either way a
line is a lead: a route may serve other tables or arities, which its ablation
record names.

Exits 1 if either generator answers a row wrong.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import random
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import esolangs  # noqa: E402
from esolangs.generation.grid import grid_area  # noqa: E402
from esolangs.registry import LANGUAGES, resolve  # noqa: E402

#: CONTRIBUTING.md's sustained saving, at both arities.
BAR = 0.10
ARITIES = (7, 8)


class _Unwinnable(str):
    """A program, or the template around one, that loses every race."""

    __slots__ = ()

    @property
    def source(self) -> str:
        """The text itself, as a template layout names it."""
        return self


#: Longer than any program, so a race never picks it.
UNWINNABLE = _Unwinnable("~" * 10**6)
type Tables = dict[tuple[str, int], list[str]]


def named_tables(n: int) -> dict[str, str]:
    """Return one table a named family, whose saving keeps that family's rule."""
    half = n // 2
    low = (1 << half) - 1
    rules: dict[str, Callable[[int], bool]] = {
        "parity": lambda row: row.bit_count() % 2 == 1,
        "and": lambda row: row.bit_count() == n,
        "or": lambda row: row > 0,
        "majority": lambda row: 2 * row.bit_count() > n,
        "one-hot": lambda row: row.bit_count() == 1,
        "a < b": lambda row: row >> half < row & low,
        "a = b": lambda row: row >> half == row & low,
        "adjacent ones": lambda row: row & row >> 1 != 0,
        "contains 0110": lambda row: "0110" in f"{row:0{n}b}",
        "one input": lambda row: row >> (n - 2) & 1 == 1,
        "multiplexer": lambda row: row >> (row >> (n - 2)) & 1 == 1,
        "divisible by 3": lambda row: row % 3 == 0,
    }
    return {
        name: "".join("01"[rule(row)] for row in range(1 << n))
        for name, rule in rules.items()
    }


def corpus(arities: tuple[int, ...], count: int, seed: int) -> Tables:
    """Return ``count`` random tables and every named one an arity."""
    rng = random.Random(seed)
    tables: Tables = {}
    for n in arities:
        size = 1 << n
        tables["random", n] = [
            f"{rng.getrandbits(size):0{size}b}" for _ in range(count)
        ]
        tables.update({(k, n): [table] for k, table in named_tables(n).items()})
    return tables


@contextlib.contextmanager
def switched_off(module: Any, name: str, value: object) -> Iterator[None]:
    """Replace ``name`` in ``module``: a function by one returning ``value``."""
    *path, last = name.split(".")
    owner = module
    for part in path:
        if not hasattr(owner, part):
            importlib.import_module(f"{module.__package__}.{part}")
            owner = sys.modules[f"{module.__package__}.{part}"]
        else:
            owner = getattr(owner, part)
    old = getattr(owner, last)
    setattr(owner, last, (lambda *_, **__: value) if callable(old) else value)
    try:
        yield
    finally:
        setattr(owner, last, old)


def sizes(name: str, tables: Tables, *, balance: bool = False) -> dict[Any, float]:
    """Return the mean size a family: cells where the program is drawn or balanced."""
    grid = balance or LANGUAGES[name].runtime.category == "grid_based"
    measure = grid_area if grid else len

    def size(table: str) -> int:
        shipped = esolangs.generate(name, table, balance=balance)
        if isinstance(shipped, esolangs.TemplateArtifact):
            # An input may be spelled over a line's end, which its slot hides.
            shipped = shipped.bind([0] * (len(table).bit_length() - 1)).program
        return measure(str(shipped.source))

    return {key: mean(map(size, group)) for key, group in tables.items()}


def savings(on: dict[Any, float], off: dict[Any, float]) -> dict[str, float]:
    """Return the least saving over the arities, a family."""
    found: dict[str, float] = {}
    for (family, n), size in on.items():
        saved = 1 - size / off[family, n]
        found[family] = min(found.get(family, 1.0), saved)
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


def wrong_rows(name: str, plain: Callable[[str], str], tables: Tables) -> int:
    """Return how many of two rows a family either generator answers wrong."""
    rng = random.Random(1847)
    wrong = 0
    for (_, n), group in tables.items():
        table = group[0]
        for row in rng.sample(range(1 << n), 2):
            bits = [int(bit) for bit in f"{row:0{n}b}"]
            for generator in (plain, None):
                wrong += answer(name, generator, table, bits) != table[row]
    return wrong


def verdict(
    name: str,
    module: Any,
    routes: list[tuple[str, object]],
    before: tuple[Tables, dict[Any, float], dict[Any, float]],
) -> tuple[str, list[str]]:
    """Return what switching ``routes`` off costs, and where it passes the bar."""
    tables, shipped, balanced = before
    with contextlib.ExitStack() as stack:
        for attribute, value in routes:
            stack.enter_context(switched_off(module, attribute, value))
        saved = savings(shipped, sizes(name, tables))
        squared = max(savings(balanced, sizes(name, tables, balance=True)).values())
    kept = [family for family, share in saved.items() if share >= BAR]
    if not kept and squared >= BAR:
        kept = ["balanced"]
    at_random = saved.pop("random")
    best = max(saved, key=lambda family: saved[family])
    judged = "over the bar on " + ", ".join(kept) if kept else "UNDER THE BAR"
    line = (
        f"random {at_random:5.1%}, {best} {saved[best]:5.1%},"
        f" balanced {squared:5.1%}: {judged}"
    )
    return line, kept


def audit(name: str, arities: tuple[int, ...], count: int, seed: int) -> int:
    """Print the report; return how many sampled rows were wrong."""
    declaration = LANGUAGES[name]
    package = f"esolangs.languages.{declaration.runtime.interpreter}"
    try:
        chosen = importlib.import_module(f"{package}.tests.plain")
    except ModuleNotFoundError:
        raise SystemExit(f"{name} has no tests/plain.py to compare with") from None
    module = importlib.import_module(f"{package}.generator")
    tables = corpus(arities, count, seed)
    grid = declaration.runtime.category == "grid_based"
    measure = grid_area if grid else len
    plain = {
        key: mean(measure(chosen.plain(table)) for table in group)
        for key, group in tables.items()
    }
    shipped, balanced = sizes(name, tables), sizes(name, tables, balance=True)
    before = (tables, shipped, balanced)
    wrong = wrong_rows(name, chosen.plain, tables)
    unit = "cells" if grid else "characters"
    print(f"{name}: {unit} at n={', '.join(map(str, arities))}; {wrong} rows wrong")
    for n in arities:
        ratios = {k[0]: plain[k] / shipped[k] for k in shipped if k[1] == n}
        family = max(ratios, key=lambda key: ratios[key])
        print(
            f"  n={n}: plain {plain['random', n]:,.0f}, shipped"
            f" {shipped['random', n]:,.0f} on random tables"
            f" ({ratios['random']:.1f}x); up to {ratios[family]:.0f}x on {family}"
        )
    under: list[tuple[str, object]] = []
    for route, (attribute, value) in chosen.ROUTES.items():
        # A generator returning text has no ``None`` to fall back on.
        for stand_in in (value, UNWINNABLE) if value is None else (value,):
            try:
                line, kept = verdict(name, module, [(attribute, stand_in)], before)
                break
            except (TypeError, AttributeError):
                if stand_in is not None:
                    raise
        if not kept:
            under.append((attribute, stand_in))
        print(f"  {route:30} {line}")
    if len(under) > 1:
        line, _ = verdict(name, module, under, before)
        print(f"  {f'all {len(under)} under the bar':30} {line}")
    return wrong


def main(argv: list[str] | None = None) -> int:
    """Audit each language named; return the exit status."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("language", nargs="+")
    parser.add_argument("--arity", type=int, nargs="+", default=list(ARITIES))
    parser.add_argument("--tables", type=int, default=10, help="random, an arity")
    parser.add_argument("--seed", type=int, default=1847)
    args = parser.parse_args(argv)
    try:
        names = [resolve(language) for language in args.language]
    except ValueError as exc:
        parser.error(str(exc))
    wrong = [audit(name, tuple(args.arity), args.tables, args.seed) for name in names]
    return int(any(wrong))


if __name__ == "__main__":
    raise SystemExit(main())
