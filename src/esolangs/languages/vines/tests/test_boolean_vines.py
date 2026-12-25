"""Tests for the Vines Boolean generator: its columns and its walk."""

import random

import pytest

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import Machine, machine
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import (
    _drawn,
    _grid,
    _machine_grid,
    _pairs,
    _walk,
    _writers,
)
from tests.support.execution import run_observed as run


def _table(rule, n: int) -> str:
    return "".join(str(int(rule(row))) for row in range(1 << n))


def _less(row: int) -> bool:
    """Whether the first three inputs' number is under the last three's."""
    return row >> 3 < row & 7


def _answer(source: str, n: int, row: int) -> str:
    bits = iter(f"{row:0{n}b}")
    program = "".join(PAIR[int(next(bits))] if ch == "$" else ch for ch in source)
    return run("Vines", program).output[-1]


def _check(source: str, table: str, rows=None) -> None:
    """Run the template's rows, all of them by default."""
    n = len(table).bit_length() - 1
    for row in range(1 << n) if rows is None else rows:
        assert _answer(source, n, row) == PAIR[int(table[row])], row


@pytest.mark.medium
def test_every_number_of_columns_answers() -> None:
    """One pair to ten inputs' sixteen, some inputs ignored."""
    rng = random.Random(1847)
    for n in range(1, 11):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        rows = None if n < 7 else rng.sample(range(1 << n), 40)
        _check(_drawn(*_grid(table)).source, table, rows)
    for table in (
        "".join(bit * 2 for bit in _table(lambda row: row % 7 in {1, 2, 4}, 6)),
        _table(lambda row: row % 7 in {1, 2, 4}, 6) * 2,
    ):
        _check(_drawn(*_grid(table)).source, table)


@pytest.mark.medium
def test_every_walk_answers_every_row() -> None:
    """Few and many states, and inputs the table ignores."""
    for rule, n in (
        (_less, 6),
        (lambda row: row % 5 == 0, 6),
        (lambda row: 2 * row.bit_count() > 6, 6),
        (lambda row: row > 0, 6),
        # The second of seven inputs is ignored, then the first and last.
        (lambda row: ((row >> 6) + (row & 31).bit_count()) % 3 == 0, 7),
        (lambda row: (row >> 1 & 31) % 3 == 0, 7),
    ):
        table = _table(rule, n)
        walk = _walk(table)
        assert walk is not None
        _check(walk.source, table)


def test_a_walk_wins_by_area() -> None:
    """Parity of ten inputs; the lookup took 4,410 cells."""
    table = _table(lambda row: row.bit_count() % 2, 10)
    program = esolangs.generate("Vines", table).source
    lookup = _drawn(*_grid(table)).source
    assert (grid_area(program), grid_area(lookup)) == (2880, 4410)
    _check(program, table, [0, 1, 511, 512, 1023])


def test_a_walk_skips_the_cells_a_state_keeps() -> None:
    """Thirteen inputs fill a state's row, so longer walks go on in the next."""
    parity = machine(_table(lambda row: row.bit_count() % 2, 4))
    assert parity is not None
    for n in (12, 13, 14, 27):
        source = _drawn(*_machine_grid(n, list(range(n)), parity)).source
        for row in (0, 1, 1 << (n - 1), (1 << n) - 1, 0b1011 << (n - 4)):
            assert _answer(source, n, row) == PAIR[row.bit_count() % 2]


def test_a_wrong_move_is_caught() -> None:
    """The positive control: parity whose state 1 stays on a 1."""
    table = _table(lambda row: row.bit_count() % 2, 4)
    broken = Machine(((0, 1), (1, 1)), (False, True), 0)
    source = _drawn(*_machine_grid(4, list(range(4)), broken)).source
    with pytest.raises(AssertionError):
        _check(source, table)


def test_a_column_costs_two_cells_a_row_at_most() -> None:
    """The writers are two columns a pair, however long their first cells are."""
    for k in range(6, 17):
        grid: dict[tuple[int, int], str] = {}
        width = _writers(grid, "1" * (1 << k), k)
        assert width == 2 * _pairs(k) + 1
        assert max(col for _, col in grid) < width
        rows = max(row for row, _ in grid) + 1
        assert rows <= (1 << k) // _pairs(k) + 11 * k
