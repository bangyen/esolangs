"""Execution tests for the Smu boolean generator."""

import pytest

from esolangs.languages.smu import generator as tools
from esolangs.languages.smu.interpreter import run
from esolangs.languages.smu.walk import walked
from esolangs.runtime.io import ScriptedIO


def execute(program: str, row: int, n: int) -> tuple[str, int]:
    io = ScriptedIO(format(row, f"0{n}b"))
    run(program, io)
    return io.getvalue(), io.position()


@pytest.mark.medium
def test_every_three_input_table_runs_every_row() -> None:
    """Folds, pads and macros all answer, and every table reads all its bytes."""
    for value in range(256):
        table = format(value, "08b")
        program = tools.smu(table)
        for row in range(8):
            assert execute(program, row, 3) == (table[row], 3), (table, row)


def test_macro_break_even_stays_inline() -> None:
    """At (uses - 1) * len == (uses + 2) * len(name) the subtree stays inline.

    The repeated ``(b)m`` costs four characters and is used twice.
    A one-character name would tie the inlined size.
    """
    program = tools.smu("0010101000111010")
    assert program.count("(b)m") == 2
    assert "a(b)ma" not in program


def test_an_ignored_input_is_one_pad(monkeypatch: pytest.MonkeyPatch) -> None:
    """Equal halves are ``(X)m``, three characters, not ``(X)(X)n``."""
    monkeypatch.setattr(tools, "walked", lambda _: None)
    inner = "0110100110010110"
    for at in (0, 2):
        low = 4 - at
        table = "".join(
            inner[row >> (low + 1) << low | row & ((1 << low) - 1)] for row in range(32)
        )
        program = tools.smu(table)
        for row in range(32):
            assert execute(program, row, 5) == (table[row], 5), (at, row)
    # The first pad also defines ``m``; each further one costs three.
    assert len(tools.smu(inner * 4)) - len(tools.smu(inner * 2)) == 3


def test_a_loop_reads_once_past_the_input() -> None:
    """Its answer is picked by the bit at the input's end, on every row."""
    for n, size in ((4, 172), (9, 172)):
        table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << n))
        program = walked(table)
        assert program is not None
        assert len(program) == size
        for row in range(1 << n):
            io = ScriptedIO(f"{row:0{n}b}")
            run(program, io)
            assert (io.getvalue(), io.past_end) == (table[row], 1), (n, row)
