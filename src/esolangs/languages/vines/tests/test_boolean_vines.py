"""Tests for the Vines Boolean generator's walk by a state machine."""

import pytest

import esolangs
from esolangs.generation.projection import read_at
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _drawn, _machine_grid, _machine_layouts
from esolangs.languages.vines.machine import Machine, machine, machines, writes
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


def _answer(found: Machine, bits: list[int]) -> bool | None:
    state: int | None = found.start
    for bit in bits:
        assert state is not None
        state = found.moves[bit][state]
    assert state is not None
    return found.answers[state]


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


def test_a_walk_skips_the_cells_a_state_keeps() -> None:
    """Thirteen inputs fill a state's row, so longer walks go on in the next."""
    parity = machine(_table(lambda row: row.bit_count() % 2, 4))
    assert parity is not None
    for n in (12, 13, 14, 27):
        for invert in (False, True):
            order = list(range(n))[::-1]
            source = _drawn(*_machine_grid(n, order, parity, invert=invert)).source
            for row in (0, 1, 1 << (n - 1), (1 << n) - 1, 0b1011 << (n - 4)):
                bits = iter(f"{row:0{n}b}")
                program = "".join(
                    PAIR[int(next(bits))] if ch == "$" else ch for ch in source
                )
                assert run("Vines", program).output[-1] == PAIR[row.bit_count() % 2]


def test_a_machine_answers_its_table_with_few_states() -> None:
    for rule, n, states in (
        (lambda row: row.bit_count() % 2, 8, 2),
        (lambda row: row.bit_count() % 3 == 0, 8, 3),
        (lambda row: row % 5 == 0, 8, 5),
        (lambda row: 2 * row.bit_count() > 8, 8, 6),
        (lambda row: row & row >> 1 > 0, 8, 3),
    ):
        table = _table(rule, n)
        found = machine(table)
        assert found is not None
        assert len(found.answers) == states
        for row in range(1 << n):
            bits = [row >> (n - 1 - i) & 1 for i in range(n)]
            assert _answer(found, bits) == (table[row] == "1")
    # In step, two numbers compare with as many states at any width.
    walks = {tuple(order): walk for order, walk in machines(_table(_less, 6), 6)}
    in_step = walks[0, 3, 1, 4, 2, 5]
    assert len(in_step.answers) == 7
    table = read_at(_table(_less, 6), [0, 3, 1, 4, 2, 5], 6)
    for row in range(64):
        bits = [row >> (5 - i) & 1 for i in range(6)]
        assert _answer(in_step, bits) == (table[row] == "1")


def test_a_sum_carries_one_bit_from_the_last_input() -> None:
    """Four states add at any width; from the first input there is no machine."""
    for half in (4, 5):
        size = 1 << half
        table = _table(lambda row, s=size: row // s + row % s >= s, 2 * half)
        walks = list(machines(table, 2 * half))
        assert [len(walk.answers) for _, walk in walks] == [4]
        order, walk = walks[0]
        assert order[:2] == [2 * half - 1, half - 1]
        for row in range(1 << 2 * half):
            bits = [row >> (2 * half - 1 - i) & 1 for i in order]
            assert _answer(walk, bits) == (table[row] == "1")
    program = esolangs.generate("Vines", table).source
    assert len(program) == 566
    _check(program, table, [0, 31, 32, 63, 512, 527, 528, 991, 992, 993, 1023])


def test_a_table_past_the_states_has_no_machine() -> None:
    """Four inputs choose one of sixteen futures, one more than a digit leaves."""
    distinct = "".join(f"{value:04b}" for value in range(16))
    assert machine(distinct) is None


def test_each_move_is_written_once() -> None:
    found = machine(_table(lambda row: row % 5 == 0, 8))
    assert found is not None
    cells = {}
    for value, state, zero, one in writes(found):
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
