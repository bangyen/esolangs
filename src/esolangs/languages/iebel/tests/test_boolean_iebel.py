"""Tests for the IEBEL Boolean generator."""

import pytest

import esolangs
from esolangs.languages.iebel.generator import _halved
from esolangs.languages.iebel.interpreter import _execute
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        assert_every_row("IEBEL", table)


def _check_constants() -> None:
    assert_analysis_complement("IEBEL", "SubtreeDiagram", "00000001")
    from esolangs.languages.iebel.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            commands = n + (1 if n <= 7 else 2)
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("IEBEL", bit * (1 << n), **options).source
                peak = 0
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    stdin = esolangs.encode_inputs(
                        "IEBEL", list(map(int, f"{row:0{n}b}"))
                    )
                    io = ReadFirstIO(stdin + "Q", expected=n)
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, commands, written=written)
                    assert steps == commands
                    assert io.getvalue() == bit
                    assert io.past_end == 0
                    peak = max(peak, written.bits)
                    assert written.bits == 266 + commands.bit_length() + n.bit_length()
                    assert io.input_char() == ord("Q")
    assert three_input_corpus_size("IEBEL") == 23018


@pytest.mark.parametrize(
    "words", [range(0, 256, 15), pytest.param(range(256), marks=pytest.mark.slow)]
)
def test_the_halving_prints_each_bit(words: range) -> None:
    """``_halved`` entered with ``shift`` at ``bit + 1`` prints that bit of ``word``."""
    for value in words:
        for bit in range(8):
            lines = [f"2 {value} 0", "1 49 0", "3 48 0", *["8 6 -5"] * (bit + 1)]
            lines += _halved(2, 4, 6, 8, len(lines))
            io = ScriptedIO("")
            _execute("\n".join(lines), io)
            assert io.getvalue() == str(value >> bit & 1), (value, bit)
