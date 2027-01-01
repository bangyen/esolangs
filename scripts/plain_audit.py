"""Audit a generator against the simplest one that works for its language.

A package's ``tests/plain.py`` holds ``plain(table)``, which returns a program
(the template, its slots in input order, where a program embeds its inputs), and
``ROUTES``: each optimization of the shipped generator by an attribute of the
generator module, or of a module beside it (``shared.build``), and its stand-in:
a constant's value, what a function returns, a function to call instead, or
``...`` for a program too long to win.  With every route off the generator has
to write ``plain``'s program, so an optimization nobody listed shows.

The report prices each route alone, then those under the bar together, on the 12
``benchmark`` tables at n=8, 10 and 12. The bar: at least 10% shorter by
geometric mean, and at least two of the tables shorter; or at least 10% shorter
on random tables, which most tables look like and one in 12 is, at the best of
n=8, 10, 12 and 14, the last built only where the others miss. A
route that fails both but makes no program longer is timed too, and stays if it
saves as much in steps to its answer (the halt, or the repeat that decides a
row that never halts); a table it cannot time is named.  A route under both
stays too if switching it off alone makes a ``guard`` program over 5% longer,
and the guard set's geomean, on over off, is below 1. Routes that cover for each
other all read 0, so drop one and price the rest again.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib
import json
import math
import random
import signal
import sys
import tomllib
from collections.abc import Callable, Iterable, Iterator, Mapping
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
from esolangs.runtime._termination import _termination_result  # noqa: E402
from esolangs.vm import make_vm, run_until_halt_or_cycle  # noqa: E402

#: A route is kept at this size ratio or less, on this many tables or more.
MOST, TABLES = 0.90, 2
ARITIES = (8, 10, 12)
#: The random tables of the second way to pass, at ``ARITIES`` and at ``PEAK``: a
#: denser table often pays only past n=12.  The first is one of the 12.  Smaller
#: tables vary more, so as many rows are read at n=8 as at 12: on three tables there
#: ``B-tapemark``'s fold was 0.8995 and on 100 0.921.
RANDOM = ("random", *(f"random {k}" for k in range(2, 49)))
PEAK = 14
#: CONTRIBUTING.md's canonical set, which ships at any saving.
CANONICAL = frozenset({"constants", "ignored inputs", "shared subtrees"})
#: The most a route may lengthen a benchmark program: 3 of 547 routes lengthened
#: any, by 3.8% at most (2026-12-25).
LONGER = 1.05
#: The arities of the tables no route may lengthen, nor its removal.
GUARD = tuple(range(5, 13))
#: Processor seconds a program may take without a route before it counts as lost.
SECONDS = 30
#: The labels that ask ``_job`` for steps, and for the sizes at ``PEAK``.
STEPS = "steps: "
AT_PEAK = "peak: "
GUARDED = "guard: "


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


def guard(n: int) -> dict[str, str]:
    """Return the tables no route nor its removal may make over 5% longer.

    The 12, both constants and ``random`` at ``n - 1`` with an input ignored
    first, second, in the middle or last.

    Removing Vertical bar's whole rows, which the bar's tables no longer need,
    made random n=6 12.5% longer and ignored-input tables at n=8 12% and 31%.
    Removing BFStack's popped codes, which its shared loop read covers elsewhere,
    made the table with its second input ignored 1.13 times as long at n=10 and
    1.27 at n=12.
    """
    rest, low = benchmark(n - 1)["random"], n // 2
    return (
        benchmark(n)
        | {"zero": "0" * (1 << n), "one": "1" * (1 << n)}
        | {
            f"ignored {at}": "".join(
                rest[row >> at + 1 << at | row & (1 << at) - 1] for row in range(1 << n)
            )
            for at in (0, low, n - 2, n - 1)
        }
    )


def random_tables(n: int) -> dict[str, str]:
    """Return 48 tables of :data:`RANDOM` at n=8, 12 at 10 and three from 12 on.

    The first is as ``benchmark`` has it.
    """
    return {
        name: "".join(
            "01"[_hashed("dense" if name == RANDOM[0] else name, n, row)[0] & 1]
            for row in range(1 << n)
        )
        for name in RANDOM[: max(3, 3 << 12 >> n)]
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


def _same(source: object, plain: object) -> bool:
    """Compare text as text, whatever holds it, and a raster by its pixels."""
    return str(source) == plain if isinstance(plain, str) else source == plain


def admitted(name: str, tables: list[str]) -> list[str]:
    """Return the tables ``name`` writes a program for: a cap refuses the others."""
    found = []
    for table in tables:
        with contextlib.suppress(esolangs.GeneratorCapError):
            esolangs.generate(name, table)
            found.append(table)
    return found


def unlisted(name: str, tables: list[str]) -> list[str]:
    """Return the tables whose program, every route off, is not the plain one."""
    chosen = package(name, "tests.plain")
    tables = admitted(name, tables)
    with without(name, chosen.ROUTES):
        return [
            table
            for table in tables
            if not _same(esolangs.generate(name, table).source, chosen.plain(table))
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


class _UndecidedError(Exception):
    """A row the decider settles without a step count (a random machine's branches)."""


def _decided(name: str, source: object, stdin: str) -> int:
    """Return the steps until one row's answer is decided, as ``esolangs`` decides it.

    A language that answers by halting or not (``answer_mode`` termination)
    takes the commands ``evaluate``'s decider reports: to the halt, or to the
    state it finds repeated.  One whose run ends at a repeat (periodic
    completion, or an exact repeat) takes the steps ``esolangs.run``'s repeat
    driver does.  Any other steps until it halts; a final dump is not counted.
    """
    if LANGUAGES[name].contract.answer_mode == "termination":
        decision = _termination_result(name, source, stdin).decision  # type: ignore[arg-type]
        if decision.commands is None:
            raise _UndecidedError("decided by branches, not steps")
        return decision.commands
    vm = make_vm(name, source, stdin=stdin)  # type: ignore[arg-type]
    taken = 0

    def step() -> None:
        nonlocal taken
        vm.step()
        taken += 1

    repeating = getattr(vm, "_complete_repeating", None)
    if repeating is not None and repeating(step) is not None:
        return taken
    while not vm.halted:
        step()
    return taken


def steps(name: str, program: esolangs.Artifact, table: str) -> int:
    """Return the steps until the answer is decided, over the first, last and two rows.

    :func:`_decided` says when that is.  An interpreter's
    ``decided_steps(source)`` counts its decider's steps without stepping.
    """
    rows = (0, len(table) - 1, *random.Random(1).sample(range(len(table)), 2))
    folder = LANGUAGES[name].runtime.interpreter
    counted = getattr(
        importlib.import_module(f"esolangs.languages.{folder}.interpreter"),
        "decided_steps",
        None,
    )
    total = 0
    for row in rows:
        run = program.bind([int(b) for b in f"{row:0{len(table).bit_length() - 1}b}"])
        if counted is not None and not run.stdin:
            total += counted(run.program.source)
        else:
            total += _decided(name, run.program.source, run.stdin)
    return total


def measure(
    name: str,
    routes: Routes,
    *,
    timed: bool = False,
    peak: bool = False,
    guarded: bool = False,
    missed: dict[tuple[str, int], str] | None = None,
) -> Sizes:
    """Return the benchmark programs' sizes, ``routes`` off; those lost are left out.

    ``timed`` returns their steps instead; ``peak`` the random tables' sizes at
    ``PEAK``, nothing past the input limit; ``guarded`` the ``guard`` tables'
    sizes.  ``missed`` gets each table left out and why: ``timer``, ``cap`` or
    what the decider said.
    """
    area = by_area(name)
    found: Sizes = {}
    missed = {} if missed is None else missed
    signal.signal(signal.SIGVTALRM, _expire)
    with without(name, routes):
        for n in GUARD if guarded else (PEAK,) if peak else ARITIES:
            tables = guard(n) if guarded else {} if peak else benchmark(n)
            if not timed and not guarded:
                tables |= random_tables(n)
            for family, table in tables.items():
                signal.setitimer(signal.ITIMER_VIRTUAL, SECONDS)
                try:
                    program = esolangs.generate(name, table)
                    source = program.source
                    if timed:
                        size = steps(name, program, table)
                    elif area and isinstance(source, str):
                        size = grid_area(source)
                    else:
                        size = source_units(source)
                    found[family, n] = size
                except _OutOfTime:
                    missed[family, n] = "timer"
                except esolangs.GeneratorCapError:
                    missed[family, n] = "cap"
                except _UndecidedError as exc:
                    missed[family, n] = str(exc)
                finally:
                    signal.setitimer(signal.ITIMER_VIRTUAL, 0)
    return found


def compare(on: Sizes, off: Sizes) -> tuple[float, int]:
    """Return the size ratio, and how many tables are shorter with the route."""
    logs: dict[str, float] = {}
    both = [
        key
        for key in on.keys() & off.keys()
        if key[0] not in RANDOM[1:] and key[1] != PEAK
    ]
    for key in both:
        logs[key[0]] = logs.get(key[0], 0.0) + math.log(on[key] / off[key])
    ratio = math.exp(sum(logs.values()) / max(len(both), 1))
    return ratio, sum(log < -1e-9 for log in logs.values())


def randomly(on: Sizes, off: Sizes) -> float:
    """Return the size ratio on the random tables, at the arity where it is least."""
    best = 1.0
    for n in (*ARITIES, PEAK):
        keys = [(name, n) for name in RANDOM]
        logs = [math.log(on[k] / off[k]) for k in keys if k in on and k in off]
        if logs:
            best = min(best, math.exp(sum(logs) / len(logs)))
    return best


def lost(on: Sizes, off: Sizes) -> set[tuple[str, int]]:
    """Return the programs only the route writes; ``PEAK`` is not always built."""
    return {key for key in on.keys() - off.keys() if key[1] != PEAK}


def clears(on: Sizes, off: Sizes) -> bool:
    """Say whether a route is worth keeping: by size, or no program without it."""
    ratio, shorter = compare(on, off)
    return (
        bool(lost(on, off))
        or (ratio <= MOST and shorter >= TABLES)
        or randomly(on, off) <= MOST
    )


def longer(on: Sizes, off: Sizes) -> int:
    """Return how many programs the route makes longer."""
    both = on.keys() & off.keys()
    return sum(on[k] > off[k] for k in both if k[0] not in RANDOM[1:] and k[1] != PEAK)


def lengthened(by_route: Mapping[str, Sizes | str]) -> dict[str, list[tuple[str, int]]]:
    """Return the benchmark programs each route makes over ``LONGER`` longer.

    The canonical set too, which no saving is asked of.
    """
    on = by_route[""]
    found = {
        route: [
            key
            for key in on.keys() & off.keys()
            if key[0] not in RANDOM[1:] and on[key] > LONGER * off[key]
        ]
        for route, off in by_route.items()
        if isinstance(on, dict) and isinstance(off, dict)
        if not route.startswith(STEPS)
    }
    return {route: sorted(keys) for route, keys in found.items() if keys}


def hastens(on: Sizes, off: Sizes) -> bool:
    """Say whether a route no program is longer for is worth keeping by its steps."""
    ratio, fewer = compare(on, off)
    return ratio <= MOST and fewer >= TABLES


type Missed = dict[tuple[str, int], str]


def _job(
    job: tuple[str, str, tuple[str, ...]],
) -> tuple[str, str, Sizes | str, Missed]:
    """Price one entry in a process of its own: a cache would hide the route."""
    name, label, off = job
    routes = package(name, "tests.plain").ROUTES
    missed: Missed = {}
    try:
        chosen = {route: routes[route] for route in off}
        timed, peak = label.startswith(STEPS), label.startswith(AT_PEAK)
        guarded = label.startswith(GUARDED)
        sizes = measure(
            name, chosen, timed=timed, peak=peak, guarded=guarded, missed=missed
        )
        return name, label, sizes, missed
    except Exception as exc:
        return name, label, repr(exc)[:90], missed


def _under(by_route: Mapping[str, Sizes | str]) -> list[str]:
    """Return the routes under the bar by size, the canonical set apart."""
    on = by_route[""]
    return [
        route
        for route, off in by_route.items()
        if isinstance(on, dict) and isinstance(off, dict)
        if route and route not in CANONICAL
        if not route.startswith((STEPS, GUARDED))
        if not clears(on, off)
    ]


def _longer(by_route: Mapping[str, Sizes | str], route: str) -> int:
    on, off = by_route[""], by_route[route]
    return longer(on, off) if isinstance(on, dict) and isinstance(off, dict) else 0


def faster(by_route: Mapping[str, Sizes | str], route: str) -> bool:
    """Say whether ``route`` was timed and stays for its steps."""
    on, off = by_route.get(STEPS), by_route.get(STEPS + route)
    return isinstance(on, dict) and isinstance(off, dict) and hastens(on, off)


def guards(by_route: Mapping[str, Sizes | str], route: str) -> bool:
    """Say whether ``route`` stays for the ``guard`` programs.

    Switching it off loses or lengthens one over 5%, and over the programs
    built both ways the geomean, on over off, is below 1: a route that hurts
    the guard set more than it helps it goes.
    """
    on, off = by_route.get(GUARDED), by_route.get(GUARDED + route)
    if not isinstance(on, dict) or not isinstance(off, dict):
        return False
    both = on.keys() & off.keys()
    net = sum(math.log(on[key] / off[key]) for key in both)
    return any(key not in off or off[key] > LONGER * on[key] for key in on) and (
        len(both) < len(on) or net < 0
    )


def failing(by_route: Mapping[str, Sizes | str]) -> list[str]:
    """Return the routes that stay neither for their size, their steps nor a guard."""
    return [
        route
        for route in _under(by_route)
        if not faster(by_route, route) and not guards(by_route, route)
    ]


def price(
    names: list[str], jobs: int, missing: dict[str, dict[str, Missed]] | None = None
) -> dict[str, dict[str, Sizes | str]]:
    """Return each language's sizes by route switched off, ``""`` for none.

    The steps of a route under the bar, and of none, are beside them by ``STEPS``.
    ``missing`` gets, by language and label, the tables each job left out.
    """
    found: dict[str, dict[str, Sizes | str]] = {name: {} for name in names}
    missing = {} if missing is None else missing
    with get_context("spawn").Pool(jobs, maxtasksperchild=1) as pool:

        def run(work: list[tuple[str, str, tuple[str, ...]]]) -> None:
            for name, label, sizes, missed in pool.imap_unordered(_job, work):
                found[name][label] = sizes
                if missed:
                    missing.setdefault(name, {})[label] = missed

        run(
            [
                (name, route, (route,) if route else ())
                for name in names
                for route in ("", *package(name, "tests.plain").ROUTES)
            ]
        )
        peaks: list[tuple[str, str, tuple[str, ...]]] = []
        for name, by_route in found.items():
            low = _under(by_route)
            peaks += [
                (name, AT_PEAK + r, (r,) if r else ()) for r in low and ["", *low]
            ]
        run(peaks)
        for by_route in found.values():
            for label in [label for label in by_route if label.startswith(AT_PEAK)]:
                sizes, at = by_route[label.removeprefix(AT_PEAK)], by_route.pop(label)
                if isinstance(sizes, dict) and isinstance(at, dict):
                    sizes.update(at)
        timed: list[tuple[str, str, tuple[str, ...]]] = []
        for name, by_route in found.items():
            slow = [route for route in _under(by_route) if not _longer(by_route, route)]
            timed += [
                (name, STEPS + r, (r,) if r else ()) for r in slow and ["", *slow]
            ]
        run(timed)
        guarding: list[tuple[str, str, tuple[str, ...]]] = []
        for name, by_route in found.items():
            low = failing(by_route)
            guarding += [
                (name, GUARDED + r, (r,) if r else ()) for r in low and ["", *low]
            ]
        run(guarding)
        together = []
        for name, by_route in found.items():
            under = tuple(failing(by_route))
            if len(under) > 1:
                together.append((name, f"these {len(under)} together", under))
        run(together)
    return found


def _speed(by_route: Mapping[str, Sizes | str], route: str) -> str:
    on, off = by_route.get(STEPS), by_route.get(STEPS + route)
    if not (isinstance(on, dict) and isinstance(off, dict)):
        return ""
    ratio, fewer = compare(on, off)
    return f"; steps {ratio:.3f}, {fewer} tables faster"


def answers(
    name: str,
    plain: Callable[[str], Any] | None,
    table: str,
    rows: Iterable[list[int]],
) -> list[str]:
    """Return what the plain program, or the shipped one, prints for each row.

    Each program is built once: Unary's compress for longer than they run.
    """
    language = esolangs.Language(name)
    shipped = esolangs.generate(name, table)
    built: Any = shipped if plain is None else plain(table)
    found = []
    for bits in rows:
        program, stdin = built, ""
        if isinstance(shipped, esolangs.TemplateArtifact):
            if plain is None:
                program = shipped.bind(bits).program
            else:
                # An input the shipped program ignores may be written alike for both.
                pair = next(two for two in shipped.bindings.setters if two[0] != two[1])
                for bit in bits:
                    slot = shipped.bindings.char * len(pair[bit])
                    program = program.replace(slot, pair[bit], 1)
            if LANGUAGES[name].contract.answer_mode == "termination":
                # A template that answers by halting (0) or repeating a state (1).
                machine = make_vm(name, program)
                halts = run_until_halt_or_cycle(machine, limit=10**7)
                found.append("0" if halts else "1")
                continue
        elif LANGUAGES[name].contract.answer_mode == "termination":
            result = esolangs.ProgramArtifact(program, name).evaluate(bits)
            found.append(str(result.answer))
            continue
        else:
            stdin = esolangs.encode_inputs(name, bits, truth_table=table)
        output = language.run(program, stdin=stdin).observation.output
        # A failed run prints nothing, which has no answer to read.
        found.append("")
        with contextlib.suppress(esolangs.ProgramError):
            found[-1] = esolangs.read_answer(name, output)
    return found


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
    missing: dict[str, dict[str, Missed]] = {}
    found = price(names, args.jobs, missing)
    for name, by_route in found.items():
        on = by_route.pop("")
        print(name)
        for label, missed in sorted(missing.get(name, {}).items()):
            if label.startswith(STEPS):
                named = ", ".join(f"{f}@{n} ({why})" for (f, n), why in missed.items())
                print(f"  {label:32} {len(missed)} tables unmeasured: {named}")
        for route, off in by_route.items():
            if route.startswith((STEPS, GUARDED)) and isinstance(off, dict):
                continue
            if isinstance(on, str) or isinstance(off, str):
                print(f"  {route:32} ERROR {off if isinstance(off, str) else on}")
                bad = True
                continue
            ratio, shorter = compare(on, off)
            kept = (
                route in CANONICAL
                or clears(on, off)
                or faster(by_route, route)
                or guards(by_route, route)
            )
            bad |= not kept
            gone = len(lost(on, off))
            print(
                f"  {route:32} {ratio:.3f}, {shorter:2} tables shorter"
                + f"; random {randomly(on, off):.3f}"
                + f", {gone} programs lost" * bool(gone)
                + _speed(by_route, route)
                + "; off, a guard program over 5% longer" * guards(by_route, route)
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
