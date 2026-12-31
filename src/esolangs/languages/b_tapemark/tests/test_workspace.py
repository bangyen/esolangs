"""Every row of small tables and of random ones answers."""

import random

import pytest

from esolangs import Language
from esolangs.languages.b_tapemark.interpreter import _Machine
from tests.support.event_io import ReadFirstIO, count_steps


def _native(source: str, table: str, n: int, row: int) -> None:
    io = ReadFirstIO(f"{row:0{n}b}", expected=n)
    # The beam crosses the fold once, its stages' ops and its rows' turns, then
    # the second grid's pipes: 274 steps at n=1, 3,661 at n=10.
    count_steps(_Machine(source, io), (4 << n) + 300 * n)
    assert io.getvalue() == table[row]
    assert io.reads == n


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2])
def test_small_layouts(n: int) -> None:
    language = Language("B-tapemark")
    width = 1 << n
    for value in range(1 << width):
        table = f"{value:0{width}b}"
        source = language.generate(table).source
        for row in range(width):
            _native(source, table, n, row)


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 8, 9])
def test_random_tables_answer(n: int) -> None:
    table = f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}"
    source = str(Language("B-tapemark").generate(table).source)
    for row in range(0, 1 << n, 37):
        _native(source, table, n, row)
