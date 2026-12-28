"""Tests for the IRC trench generator's pair cells."""

import random

import pytest

from esolangs.languages.irc_trench import generator
from esolangs.languages.irc_trench.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import TableWitness


def _out(program: str, row: str) -> str:
    io = ScriptedIO(row)
    run(program, io)
    return io.getvalue()


def _rows(program: str, table: str, n: int, rows: range | list[int]) -> list[int]:
    """Return the rows answered wrong; one left with input unread counts as wrong."""
    wrong = []
    for row in rows:
        io = ScriptedIO(f"{row:0{n}b}")
        run(program, io)
        if io.progress() != n or io.getvalue() != table[row]:
            wrong.append(row)
    return wrong


@pytest.mark.parametrize("bits", range(16))
def test_one_cell_answers_both_rows_of_the_last_input(bits: int) -> None:
    # Two inputs: every pair of cells, each kind on each side, so the decoder
    # meets the four cell kinds under both values of the input it reads.
    table = f"{bits:04b}"
    program = generator._pairs(table, 2)
    assert _rows(program, table, 2, range(4)) == []


def test_the_decoder_answers_every_row_it_serves() -> None:
    # After the reads layer 1 runs on the row pair's cell, and the decoder pops no
    # junk below its own pushes, so its answer depends on that cell and the last
    # input alone; the four kinds by two inputs are checked above, and here whole
    # programs where the pair cells win: every row at n <= 8, sampled rows above.
    draw = random.Random(24)
    for n in (6, 7, 8, 10, 12, 14):
        table = TableWitness(n, "random", 1847).table()
        program = generator.irc_trench(table)
        assert program == generator._pairs(table, n), n
        rows = range(1 << n) if n <= 8 else draw.sample(range(1 << n), 12)
        assert _rows(program, table, n, rows) == [], n


def test_pair_cells_win_a_random_table_and_print_every_row() -> None:
    table = TableWitness(8, "random", 1847).table()  # 352 cells, one line 549
    program = generator.irc_trench(table)
    assert program == generator._pairs(table, 8)
    assert all(_out(program, f"{row:08b}") == table[row] for row in range(256))


def test_switching_the_pair_cells_off_keeps_the_other_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    table = TableWitness(8, "random", 1847).table()
    monkeypatch.setattr(generator, "_PAIRS", False)
    assert "\n" not in generator.irc_trench(table)
