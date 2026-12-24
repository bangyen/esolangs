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
those under CONTRIBUTING.md's bar are also switched off together.  Each of them
is then tried at every other arity to 16, for ``--seconds`` a language: 15 of 17
routes under the bar at n=7 and 8 paid elsewhere (2026-12-24).  What is still
idle is a lead, not a verdict: its ablation record may name other tables.

Exits 1 if either generator answers a row wrong.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import importlib
import random
import sys
import time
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
#: The largest arity a route is judged at, and the largest also balanced.
WIDEST, WIDEST_BALANCED = 16, 10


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


def shaped_tables(n: int, rng: random.Random) -> dict[str, str]:
    """Return one random table a structure that some generator exploits; n >= 4."""

    def bits(k: int) -> str:
        return f"{rng.getrandbits(1 << k):0{1 << k}b}"

    def either(blocks: tuple[str, str], count: int) -> str:
        return "".join(rng.choice(blocks) for _ in range(count))

    half = n // 2
    rest = n - half
    low = (1 << rest) - 1
    top, tail, other = bits(half), bits(rest), bits(rest)
    counts = [rng.choice("01") for _ in range((half + 1) * (rest + 1))]
    few = set(rng.sample(range(1 << n), 5))
    mask = rng.randrange(1, 1 << n)
    step = [[rng.randrange(3) for _ in range(6)] for _ in range(n)]

    def walked(row: int) -> int:
        state = 0
        for depth in range(n):
            state = step[depth][2 * state + (row >> (n - 1 - depth) & 1)]
        return state % 2

    rules: dict[str, Callable[[int], object]] = {
        "two counts": lambda row: (row >> rest).bit_count() > (row & low).bit_count(),
        "affine": lambda row: (row & mask).bit_count() % 2,
        "near parity": lambda row: row.bit_count() % 2 ^ (row == 5),
        "five ones": few.__contains__,
        "sum bit": lambda row: (row >> rest) + (row & low) >> (rest - 1) & 1,
        "three states": walked,
    }
    return {
        "random": bits(n),
        "repeated": bits(n - 2) * 4,
        "short period": bits(3) * (1 << (n - 3)),
        "two long blocks": either((bits(n - 3), bits(n - 3)), 8),
        "two short blocks": either((bits(3), bits(3)), 1 << (n - 3)),
        "ignores three": "".join(bit * 8 for bit in bits(n - 3)),
        "half zeros": bits(n - 1) + "0" * (1 << (n - 1)),
        "half ones": "1" * (1 << (n - 1)) + bits(n - 1),
        "f xor g": "".join("01"[x != y] for x in top for y in tail),
        "f picks": "".join(tail if x == "1" else other for x in top),
        "count classes": "".join(
            counts[(row >> rest).bit_count() * (rest + 1) + (row & low).bit_count()]
            for row in range(1 << n)
        ),
        "symmetric": "".join(counts[row.bit_count()] for row in range(1 << n)),
        "all zeros": "0" * (1 << n),
        "all ones": "1" * (1 << n),
        **{
            name: "".join("01"[bool(rule(row))] for row in range(1 << n))
            for name, rule in rules.items()
        },
    }


def wide_tables(n: int, rng: random.Random) -> list[tuple[str, str]]:
    """Return ``(family, table)`` pairs to try at arity ``n``, in random order."""
    if n <= 2:
        return [("every table", f"{i:0{1 << n}b}") for i in range(1 << (1 << n))]
    if n == 3:
        return [("random", f"{value:08b}") for value in rng.sample(range(256), 24)]
    tables = [*shaped_tables(n, rng).items(), *named_tables(n).items()]
    rng.shuffle(tables)
    return tables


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
    # A caller may add to the list it gets.
    stand_in = (lambda *_, **__: copy.copy(value)) if callable(old) else value
    setattr(owner, last, stand_in)
    try:
        yield
    finally:
        setattr(owner, last, old)


def shipped_size(name: str, table: str, *, balance: bool = False) -> int:
    """Return the shipped program's size: cells where drawn or balanced."""
    shipped = esolangs.generate(name, table, balance=balance)
    if isinstance(shipped, esolangs.TemplateArtifact):
        # An input may be spelled over a line's end, which its slot hides.
        shipped = shipped.bind([0] * (len(table).bit_length() - 1)).program
    grid = balance or LANGUAGES[name].runtime.category == "grid_based"
    return (grid_area if grid else len)(str(shipped.source))


def sizes(name: str, tables: Tables, *, balance: bool = False) -> dict[Any, float]:
    """Return the mean size a family: cells where the program is drawn or balanced."""
    return {
        key: mean(shipped_size(name, table, balance=balance) for table in group)
        for key, group in tables.items()
    }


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


def widely(
    name: str,
    module: Any,
    routes: dict[str, list[tuple[str, object]]],
    arities: list[int],
    seed: int,
    seconds: float,
) -> list[str]:
    """Return what each route saves at ``arities``, sharing ``seconds`` among them."""
    found: dict[str, list[tuple[float, str]]] = {route: [] for route in routes}
    rng = random.Random(seed)
    end = time.monotonic() + seconds
    tried, short = 0, []

    def compare(n: int, family: str, table: str) -> None:
        for balance in (False, True)[: 1 + (n <= WIDEST_BALANCED)]:
            on = shipped_size(name, table, balance=balance)
            for route, parts in routes.items():
                with contextlib.ExitStack() as stack:
                    for attribute, value in parts:
                        stack.enter_context(switched_off(module, attribute, value))
                    off = shipped_size(name, table, balance=balance)
                if off != on:
                    where = f"{family} at n={n}" + ", balanced" * balance
                    found[route].append((1 - on / off, where))

    for left, n in zip(range(len(arities), 0, -1), arities, strict=True):
        now = time.monotonic()
        tables = wide_tables(n, rng)
        for done, (family, table) in enumerate(tables):
            # An arity leaves its unused time to the larger ones.
            if time.monotonic() > now + max(end - now, 0) / left:
                short.append(f"{done} of {len(tables)} at n={n}")
                break
            compare(n, family, table)
            tried += 1
    cut = "; OUT OF TIME, only " + ", ".join(short) if short else ""
    lines = [f"  at the other arities to {arities[-1]}, {tried} tables{cut}:"]
    for route, saved in found.items():
        best, where = max(saved, default=(0.0, ""))
        over = sum(share >= BAR for share, _ in saved)
        if not saved:
            judged = "IDLE"
        elif over:
            judged = f"over the bar on {over} tables, best {best:.1%} on {where}"
        else:
            judged = f"UNDER THE BAR, best {best:.1%} on {where}"
        lines.append(f"  {route:30} {judged}")
    return lines


def audit(
    name: str, arities: tuple[int, ...], count: int, seed: int, seconds: float
) -> int:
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
        if losing := [key for key, ratio in ratios.items() if ratio < 1]:
            print("  PLAIN IS SMALLER on " + ", ".join(losing))
    under: dict[str, list[tuple[str, object]]] = {}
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
            under[route] = [(attribute, stand_in)]
        print(f"  {route:30} {line}")
    if len(under) > 1:
        together = f"all {len(under)} under the bar"
        parts = [part for group in under.values() for part in group]
        print(f"  {together:30} {verdict(name, module, parts, before)[0]}")
        under[together] = parts
    if under and seconds > 0:
        others = [n for n in range(1, WIDEST + 1) if n not in arities]
        print(*widely(name, module, under, others, seed, seconds), sep="\n")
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
    parser.add_argument(
        "--seconds", type=float, default=120, help="on the other arities, a language"
    )
    args = parser.parse_args(argv)
    try:
        names = [resolve(language) for language in args.language]
    except ValueError as exc:
        parser.error(str(exc))
    wrong = [
        audit(name, tuple(args.arity), args.tables, args.seed, args.seconds)
        for name in names
    ]
    return int(any(wrong))


if __name__ == "__main__":
    raise SystemExit(main())
