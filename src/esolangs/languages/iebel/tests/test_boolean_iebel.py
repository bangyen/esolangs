"""Tests for the IEBEL Boolean generator."""

import random
import re

import pytest

import esolangs
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    assert_halves_in_step,
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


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


def test_a_repeated_subtable_is_laid_once() -> None:
    """Four of six tables of two inputs: 16 of the tree's 63 nodes are left."""
    table = "0001011001110110" * 4
    artifact = esolangs.generate("IEBEL", table)
    assert artifact.source.count(" -2") == 2
    for row in range(64):
        assert artifact.evaluate(row_bits(row, 6)).answer == table[row]


def test_a_walk_reads_leading_ignored_inputs_first() -> None:
    """Two adjacent ones among the last 13 of 15 inputs."""
    table = "".join(str(int("11" in f"{r & 8191:013b}")) for r in range(1 << 15))
    artifact = esolangs.generate("IEBEL", table)
    assert artifact.source.startswith("0 0 -3\n0 0 -3\n1 49 0")
    for row in random.Random(3).sample(range(1 << 15), 60):
        assert artifact.evaluate(row_bits(row, 15)).answer == table[row]


@pytest.mark.parametrize("n", [2, 4, 6])
def test_balanced_lines_share_columns(n: int) -> None:
    """Every field ends in one column; the default is the same fields unpadded."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    plain = esolangs.generate("IEBEL", table).source
    source = esolangs.generate("IEBEL", table, balance=True).source
    assert "\n".join(" ".join(x.split()) for x in source.split("\n")) == plain
    ends = {
        tuple(match.end() for match in re.finditer(r"\S+", line))
        for line in source.split("\n")
    }
    assert len(ends) == 1


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("IEBEL", 294)
