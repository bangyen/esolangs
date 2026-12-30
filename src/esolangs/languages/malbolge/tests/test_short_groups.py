"""The short last groups: which arities take one, the decode guard, and rows."""

from __future__ import annotations

from itertools import islice

import pytest

from esolangs.languages.malbolge.generator import digits
from esolangs.languages.malbolge.generator.digits import _Short
from esolangs.languages.malbolge.interpreter import _Machine, _prepare_source
from esolangs.runtime.io import ScriptedIO
from scripts.plain_audit import guard


def _groups(n: int) -> int:
    return max(digits._LEAST_GROUPS, -(-(n - 1) // digits._READS))


def test_the_short_group_each_arity_takes() -> None:
    """Rotations only to n=4 and at 7, chains at 8, 9, 11, 12, 14, 15; 5, 6 early."""
    found = {n: digits._short(n, _groups(n)) for n in range(1, 17)}
    assert found == {
        **dict.fromkeys((1, 2, 3, 4, 7), _Short(1, 0, early=False)),
        5: _Short(0, 1, early=True),
        6: _Short(0, 2, early=True),
        8: _Short(1, 1, early=False),
        9: _Short(1, 2, early=False),
        11: _Short(2, 1, early=False),
        12: _Short(2, 2, early=False),
        14: _Short(3, 1, early=False),
        15: _Short(3, 2, early=False),
        **dict.fromkeys((10, 13, 16), None),
    }


def _short_verdicts(n: int, cap: int) -> list[bool]:
    """Return the guard's verdict on the first ``cap`` short layouts ``n`` races."""
    short = (
        layout
        for swaps in digits._swaps(n, _groups(n))
        for layout in digits._layouts(n, swaps)
        if layout.cells.gadget[-1][0] == digits._SHORT
    )
    return [digits._decodes(at, at.tables()) for at in islice(short, cap)]


@pytest.mark.medium
def test_a_short_layout_ships_only_if_it_decodes() -> None:
    """At n=12 two chains send prefixes to one cell; the guard sees it, n=8 passes.

    Their digits are read with the other groups' reads at ``'0'``, so a layout can
    list a cell that some prefix does not reach.  n=12 falls back to the shipped
    layouts.
    """
    assert all(_short_verdicts(8, 200))
    assert not any(_short_verdicts(12, 200))
    built = digits._digits(8)
    assert len(set(built.tables)) == len(built.tables)


def _wrong(n: int, tables: dict[str, str]) -> int:
    """Run every row of each table's program; an unread input counts as wrong."""
    wrong = 0
    for table in tables.values():
        image = _prepare_source(digits._digits_program(table, n))
        for row in range(1 << n):
            io = ScriptedIO(f"{row:0{n}b}")
            machine = _Machine(image, io)
            for _ in range(20_000):
                if machine.halted:
                    break
                machine.step()
            if io.getvalue() != table[row] or io._offset != n or not machine.halted:
                wrong += 1
    return wrong


@pytest.mark.slow
@pytest.mark.parametrize("n", [5, 6, 7, 8, 9])
def test_short_builds_answer_every_guard_row(n: int) -> None:
    """The 12 tables and the ignored-input ones, every row, through the machine."""
    tables = {k: v for k, v in guard(n).items() if k not in ("zero", "one")}
    assert _wrong(n, tables) == 0


@pytest.mark.parametrize("n", [3, 8, 9])
def test_no_layout_leaps_where_the_start_points(n: int) -> None:
    """The start's ``i`` reads cell 130 first, so no layout runs a ``j`` there.

    A short layout once took the word a ``j`` leaves at 130 for a work cell; the
    ``i`` then went on at 99, and the program halted after 30 commands.  It only
    won where a forced jump lead made the others longer.
    """
    pointer = digits._POINTER
    assert digits._free()[pointer] == {digits._g(pointer)}
    for swaps in digits._swaps(n, _groups(n)):
        for cells in digits._allocate(swaps, digits._short(n, _groups(n))):
            assert cells.known.get(pointer, digits._g(pointer)) == digits._g(pointer)


def _cheapest_lead(
    known: dict[int, int], lo: int, hi: int, main: digits._Planner
) -> tuple[tuple[int, int, int, int] | None, bool]:
    """Return the unpruned cheapest jump lead, and whether pruning walks every one."""
    top, leads, floors = max(known), [], []
    for cell, words in digits._free().items():
        if cell in known or cell >= digits._WALKED_STOP - 1:
            continue
        for word in words:
            v = word
            for turns in range(1, digits._WORD_TRITS):
                v = digits._rot(v)
                if lo <= v < hi - digits._LEAST_GAP // 2:
                    rest = v - lo + max(0, cell - top)
                    main.d = cell + 1
                    back = len(main.route(cell))
                    leads.append((turns * (back + 1) + rest, cell, word, turns))
                    floors.append(2 * turns + rest)
    if not leads:
        return None, True
    best = min(leads)
    return best, all(floor <= best[0] for floor in floors)


def test_the_pruned_jump_scan_finds_the_cheapest_lead() -> None:
    """Over gaps of the least width, pruning keeps the cheapest lead of them all.

    Some gaps have no lead, and in some every lead's floor is under the cheapest,
    so the scan walks them all and ends its loop with no break.
    """
    known = dict(next(digits._allocate(("", "", ""))).known)
    filled = digits._filled(known)
    stop = digits._WALKED_STOP + digits._TAIL
    filled |= {c: digits._g(c) for c in range(max(filled) + 1, stop)}
    main = digits._Planner(0, 0, [filled.get(c) for c in range(max(filled) + 1)])
    width, walked_all, empty = digits._LEAST_GAP, 0, 0
    for lo in range(0, digits._WORDS - width, 977):
        best, every = _cheapest_lead(known, lo, lo + width, main)
        assert digits._jump_cell(known, lo, lo + width) == (best and best[1:])
        empty += best is None
        walked_all += every and best is not None
    assert empty
    assert walked_all
