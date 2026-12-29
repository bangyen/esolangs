"""Every ``^`` a generated program feeds ends its right vine there.

A vine that branches is duplicated (page line 134), and the right value fed to a
``^`` "vanishes" (line 283).  The page draws no ``^`` whose right vine could
grow on, so no program may have one: under a scratch reading where the right
vine goes on from its point, it must enter nothing and meet no vine, and no
answer may change.
"""

from __future__ import annotations

import random
from functools import cache
from itertools import product
from operator import itemgetter

import pytest

from esolangs.generation.grid import grid_area
from esolangs.languages.vines import ground, interpreter
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import (
    _FLIPS,
    _OVER,
    _THIRDS,
    _UNITS,
    _drawn,
    _grid,
)
from scripts.plain_audit import benchmark
from tests.support.execution import run_observed as run

_ADVANCE = interpreter._advance


def _going_on(passes: list[int]):
    """Return ``_advance`` where a ``^``'s right vine also goes on, way ``|``."""

    def advance(vines, row, cells, memory):
        moves, on = [], []
        for x, v, p, way in vines:
            going = way == "R"
            entries = interpreter._entries(row, x, "|" if going else way)
            passes[0] += going and bool(entries)
            for col, out, way2, side in entries:
                moves.append((col, side, (out, v, p, way2)))
                if side == "R" and not any(e[1] == x and e[3] != "R" for e in entries):
                    on.append((x, col, (x, v, p, "R")))
        moves.sort(key=itemgetter(0))
        writes: dict[int, int] = {}
        arrived = list(on)
        nudges: dict[int, dict[str, tuple]] = {}
        for col, side, vine in moves:
            value, pointer, write = interpreter._act(
                row, col, vine, cells, writes, memory
            )
            if write is not None:
                writes[pointer] = write
            grown = (vine[0], value, pointer, vine[3])
            if side:
                nudges.setdefault(col, {})[side] = grown
            else:
                arrived.append((grown[0], col, grown))
        for col, sides in nudges.items():
            out, value, pointer, way = sides["L"]
            if cells:
                pointer = (pointer * 16 + sides["R"][1]) % cells
            arrived.append((out, col, (out, value, pointer, way)))
        points: dict[int, list[bool]] = {}
        for out, _, vine in arrived:
            points.setdefault(out, []).append(vine[3] == "R")
        passes[0] += sum(len(at) > 1 and any(at) for at in points.values())
        return interpreter._merge(arrived), tuple(writes.items())

    return advance


def _tables(n: int, count: int) -> list[str]:
    """Return ``count`` random tables, and the 12 at even ``n`` for a full set."""
    rng = random.Random(29 * n)
    tables = ["".join(rng.choice("01") for _ in range(1 << n)) for _ in range(count)]
    return tables + list(benchmark(n).values()) * (n % 2 == 0 and count == _FULL)


def _layouts(table: str) -> list[str]:
    """Return the template of every layout the race draws, won or not."""
    grids = [_grid(table, thirds=t, over=o) for t, o in product(_THIRDS, _OVER)]
    sources = [_drawn(*grid).source for grid in grids if grid]
    cap = min(map(grid_area, sources))
    grids = [
        _grid(table, thirds=False, over=False, spelling=spelling, cap=cap)
        for spelling in product(_FLIPS, _UNITS)
    ]
    return sources + [_drawn(*grid).source for grid in grids if grid]


def _answer(source: str, n: int, row: int) -> str:
    bits = iter(f"{row:0{n}b}")
    program = "".join(PAIR[int(next(bits))] if ch == "$" else ch for ch in source)
    return run("Vines", program).output[-1]


@cache
def _sweep(n: int, count: int) -> tuple[int, int, int]:
    """Return programs, those with a right vine going on, and answers changed."""
    rng = random.Random(n)
    programs = going = changed = 0
    for table in _tables(n, count):
        rows = [0, (1 << n) - 1, rng.randrange(1 << n)]
        for source in _layouts(table):
            programs += 1
            plain = [_answer(source, n, r) for r in rows]
            passes = [0]
            interpreter._advance = _going_on(passes)
            try:
                other = [_answer(source, n, r) for r in rows]
            finally:
                interpreter._advance = _ADVANCE
            going += passes[0] > 0
            changed += plain != other
    return programs, going, changed


#: Random tables a size in the weekly sweep; the per-push one takes a few at n=8,
#: where main's layouts had a right vine going on in 62 of 240.
_FULL = 48
_WEEKLY = (
    pytest.mark.weekly,
    pytest.mark.cost_evidence(
        "a pair's \\ on the next feeder's last ^ row, 1-62 layouts a size at n=8-14"
    ),
)
_SIZES = [
    (8, 4),
    *(pytest.param(n, _FULL, marks=_WEEKLY) for n in range(5, 15)),
]


@pytest.mark.medium
@pytest.mark.parametrize(("n", "count"), _SIZES)
def test_no_vine_goes_on_through_a_nudge(n: int, count: int) -> None:
    """Every layout of the tables at n: no right vine of a ``^`` grows on."""
    programs, going, _ = _sweep(n, count)
    assert programs >= len(_tables(n, count))
    assert going == 0


@pytest.mark.medium
@pytest.mark.parametrize(("n", "count"), _SIZES)
def test_answers_do_not_rest_on_the_right_vine_ending(n: int, count: int) -> None:
    """Where the right vine went on, no answer of the same programs changes."""
    _, _, changed = _sweep(n, count)
    assert changed == 0


def test_a_ground_pair_parting_on_the_last_feeders_row_goes_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no row clear of the last ``^``, the right vine meets the ``\\``."""
    monkeypatch.setattr(ground, "_CLEARANCE", 0)
    _sweep.cache_clear()
    try:
        _, going, _ = _sweep(8, 4)
    finally:
        _sweep.cache_clear()
    assert going > 0


def test_the_reading_has_teeth() -> None:
    """A right vine under a ``\\`` going left does go on and meet it."""
    passes = [0]
    row = " ^\\"
    vines = ((1, 0, 0, "|"), (2, 15, 0, "|"), (3, 0, 0, "|"))
    _going_on(passes)(vines, row, 0, {})
    assert passes[0] == 1
