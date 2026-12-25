"""Tests for the Vines Boolean generator: its two forms of cells."""

from itertools import product

import pytest

from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.generator import _drawn, _grid
from tests.support.execution import run_observed as run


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
def test_both_cell_forms_answer_every_row() -> None:
    """A cell a row, and three cells for four rows, with every kind of quarter."""
    for table in (
        "0110",
        "01101000",
        "01101001100101100111010010001110",
        "0" * 40 + "1" + "0" * 20 + "101",
    ):
        for thirds, over in product((False, True), repeat=2):
            grid = _grid(table, thirds=thirds, over=over)
            assert grid is not None
            _check(_drawn(*grid).source, table)
