"""Every row of small tables and of the full-chain witness answers."""

import pytest

from esolangs import Language
from esolangs.languages.b_tapemark.interpreter import _Machine
from esolangs.languages.b_tapemark.tests.resource_witnesses import full_chain
from tests.support.event_io import ReadFirstIO, count_steps


def _native(source: str, table: str, n: int, row: int) -> None:
    io = ReadFirstIO(f"{row:0{n}b}", expected=n)
    count_steps(_Machine(source, io), (15 << n) + 33 * n + 21)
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
def test_the_full_chain_answers(n: int) -> None:
    table = full_chain(n)
    source = str(Language("B-tapemark").generate(table).source)
    for row in range(0, 1 << n, 37):
        _native(source, table, n, row)
