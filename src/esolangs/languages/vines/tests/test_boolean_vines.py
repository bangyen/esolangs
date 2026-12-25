"""Tests for the Vines Boolean generator: its columns and its walk."""

import pytest

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.machine import machine
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import (
    _drawn,
    _grid,
    _machine_grid,
    _walk,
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
    """Parity of ten inputs; the lookup takes 3,535 cells."""
    table = _table(lambda row: row.bit_count() % 2, 10)
    program = esolangs.generate("Vines", table).source
    lookup = _drawn(*_grid(table, over=True)).source
    assert (grid_area(program), grid_area(lookup)) == (2880, 3535)
    _check(program, table, [0, 1, 511, 512, 1023])


def test_a_walk_skips_the_cells_a_state_keeps() -> None:
    """Thirteen inputs fill a state's row, so longer walks go on in the next."""
    parity = machine(_table(lambda row: row.bit_count() % 2, 4))
    assert parity is not None
    for n in (12, 13, 14, 27):
        source = _drawn(*_machine_grid(n, list(range(n)), parity)).source
        for row in (0, 1, 1 << (n - 1), (1 << n) - 1, 0b1011 << (n - 4)):
            assert _answer(source, n, row) == PAIR[row.bit_count() % 2]
