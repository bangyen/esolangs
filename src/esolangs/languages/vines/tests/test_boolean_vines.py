"""Tests for the Vines Boolean generator's walk by a state machine."""

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _drawn, _machine_grid, _machine_layouts
from esolangs.languages.vines.machine import coded, writes
from tests.support.execution import run_observed as run


def _table(rule, n: int) -> str:
    return "".join(str(int(rule(row))) for row in range(1 << n))


def _less(row: int) -> bool:
    """Whether the first three inputs' number is under the last three's."""
    return row >> 3 < row & 7


def _check(source: str, table: str, rows=None) -> None:
    """Run the template's rows, all of them by default."""
    n = len(table).bit_length() - 1
    for row in range(1 << n) if rows is None else rows:
        bits = iter(f"{row:0{n}b}")
        program = "".join(PAIR[int(next(bits))] if ch == "$" else ch for ch in source)
        assert run("Vines", program).output[-1] == PAIR[int(table[row])], (row, program)


@pytest.mark.medium
def test_every_walk_answers_every_row() -> None:
    """Both stored forms, the halves in step, and inputs the table ignores."""
    for rule in (
        _less,
        lambda row: row >> 3 == row & 7,
        lambda row: row % 5 == 0,
        lambda row: 2 * row.bit_count() > 6,
        lambda row: row > 0,
    ):
        table = _table(rule, 6)
        layouts = list(_machine_layouts(table, 10**6))
        assert layouts
        for layout in layouts:
            _check(layout.source, table)
    # The second of seven inputs is ignored.
    table = _table(lambda row: ((row >> 6) + (row & 31).bit_count()) % 3 == 0, 7)
    least = min(_machine_layouts(table, 10**6), key=lambda layout: len(layout.source))
    assert len(esolangs.generate("Vines", table).source) == len(least.source)
    _check(least.source, table)
    # From the last input a sum carries one bit.
    table = _table(lambda row: row // 32 + row % 32 >= 32, 10)
    program = esolangs.generate("Vines", table).source
    assert len(program) == 566
    _check(program, table, [0, 31, 32, 63, 512, 527, 528, 991, 992, 993, 1023])


def test_a_walk_skips_the_cells_a_state_keeps() -> None:
    """Thirteen inputs fill a state's row, so longer walks go on in the next."""
    parity = machine(_table(lambda row: row.bit_count() % 2, 4))
    assert parity is not None
    for n in (12, 13, 14, 27):
        for invert in (False, True):
            order = list(range(n))[::-1]
            source = _drawn(
                *_machine_grid(n, order, coded(parity), invert=invert)
            ).source
            for row in (0, 1, 1 << (n - 1), (1 << n) - 1, 0b1011 << (n - 4)):
                bits = iter(f"{row:0{n}b}")
                program = "".join(
                    PAIR[int(next(bits))] if ch == "$" else ch for ch in source
                )
                assert run("Vines", program).output[-1] == PAIR[row.bit_count() % 2]


def test_each_move_is_written_once() -> None:
    found = machine(_table(lambda row: row % 5 == 0, 8))
    assert found is not None
    cells = {}
    for value, state, zero, one in writes(found := coded(found)):
        for cell in [(state, 0)] * zero + [(state - 1, 1)] * one:
            assert cell not in cells
            cells[cell] = value
    moves = {
        (state, bit): to
        for bit in (0, 1)
        for state, to in enumerate(found.moves[bit])
        if to
    }
    assert cells == moves
