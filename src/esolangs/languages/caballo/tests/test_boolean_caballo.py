"""Tests for the Caballo Boolean generator."""

import pytest

import esolangs
from esolangs.languages.caballo.generator import looped_lookup, segment_lookup, walk
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    constant_programs,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        assert_every_row("Caballo", table)


def _check_constants() -> None:
    lookup = "0100000101100100110110000011100110011111011101100111110001000101"
    assert_analysis_complement("Caballo", "read_at", lookup, rows=(0, 5, 17, 40))
    from esolangs.languages.caballo.interpreter import run

    for n, bit, _options, program in constant_programs("Caballo", range(1, 13)):
        assert program.replace("\n", "") == "p" * n + ("ii" if bit == "1" else "i")
        for bits in ([0] * n, [1] * n):
            stdin = esolangs.encode_inputs("Caballo", bits)
            io = ReadFirstIO(stdin, expected=1)
            run(program, io)
            assert esolangs.read_answer("Caballo", io.getvalue()) == bit
            assert io.reads == 1
            assert io.position() == len(stdin)
            assert io.past_end == 0

    assert (
        sum(len(esolangs.generate("Caballo", f"{v:08b}").source) for v in range(256))
        == 11622
    )


@pytest.mark.medium
def test_the_segment_lookup_answers_with_inputs_ignored_anywhere() -> None:
    """Two segments, with pops before, among and after the reads."""
    small = "00100100110110000111101100010100"
    for used, n in (((0, 1, 2, 3, 4), 5), ((1, 2, 4, 5, 7), 9)):
        table = "".join(
            small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        program = segment_lookup(table)
        assert program is not None
        for row in range(0, 1 << n, 1 if n == 5 else 5):
            stdin = esolangs.encode_inputs("Caballo", [int(c) for c in f"{row:0{n}b}"])
            output = esolangs.run("Caballo", program, stdin=stdin).unwrap().output
            assert esolangs.read_answer("Caballo", output) == table[row], (n, row)


def test_the_looped_lookup_answers_after_ignored_inputs() -> None:
    """The fold's loops, the segment number's too, after a popped first input."""
    import random

    rng = random.Random(24)
    small = "".join(rng.choice("01") for _ in range(1 << 12))
    for n, first in ((6, 0), (13, 1)):
        table = "".join(small[row % (1 << (n - first))] for row in range(1 << n))
        program = looped_lookup(table)
        assert program is not None
        assert ("qiii[d2[d3ii3]" in program) == (n == 13)
        for row in rng.sample(range(1 << n), 12):
            stdin = esolangs.encode_inputs("Caballo", [int(c) for c in f"{row:0{n}b}"])
            output = esolangs.run("Caballo", program, stdin=stdin).unwrap().output
            assert esolangs.read_answer("Caballo", output) == table[row], (n, row)
    assert looped_lookup("0110" * 4) is not None
    assert looped_lookup("01011010" * 2) is None


def test_walks_answer_with_inputs_ignored() -> None:
    """A state machine's walk, forced where another route ships."""
    for rule in (
        lambda row: row & row >> 1 > 0,
        lambda row: row & 5 == 5,
        lambda row: (row & 0b110110).bit_count() % 3 == 1,
    ):
        table = "".join(str(int(rule(row))) for row in range(64))
        for n in (1, 3, 6):
            code = walk(table[: 1 << n])
            assert code is not None
            for row in range(1 << n):
                stdin = esolangs.encode_inputs("Caballo", row_bits(row, n))
                output = esolangs.run("Caballo", code, stdin=stdin).unwrap().output
                assert esolangs.read_answer("Caballo", output) == table[row], (n, row)
