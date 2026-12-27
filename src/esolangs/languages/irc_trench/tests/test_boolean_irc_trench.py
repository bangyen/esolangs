"""Tests for the IRC trench generator's pair cells."""

import pytest

from esolangs.languages.irc_trench import generator
from esolangs.languages.irc_trench.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import TableWitness


def _out(program: str, row: str) -> str:
    io = ScriptedIO(row)
    run(program, io)
    return io.getvalue()


@pytest.mark.parametrize("pair", ["00", "11", "01", "10"])
def test_one_cell_answers_both_rows_of_the_last_input(pair: str) -> None:
    # Two inputs, the first ignored: one cell for each of the four pairs.
    table = pair * 2
    program = generator._pairs(table, 2)
    assert [_out(program, f"{row:02b}") for row in range(4)] == list(table)


def test_pair_cells_win_a_random_table_and_print_every_row() -> None:
    table = TableWitness(8, "random", 1847).table()  # 540 cells, one line 549
    program = generator.irc_trench(table)
    assert program == generator._pairs(table, 8)
    assert all(_out(program, f"{row:08b}") == table[row] for row in range(256))


def test_switching_the_pair_cells_off_keeps_the_other_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    table = TableWitness(8, "random", 1847).table()
    monkeypatch.setattr(generator, "_PAIRS", False)
    assert "\n" not in generator.irc_trench(table)
