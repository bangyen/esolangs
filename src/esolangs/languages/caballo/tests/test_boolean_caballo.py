"""Tests for the Caballo Boolean generator."""

from itertools import pairwise

import pytest

import esolangs
from esolangs.languages.caballo.generator import paired_lookup, walk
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
        assert program.replace("\n", "") == "p" * n + ("i" if bit == "1" else "")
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
        == 12385
    )


@pytest.mark.medium
def test_the_paired_lookup_answers_with_inputs_ignored_anywhere() -> None:
    """Every change of a pair, with pops before, among and after the reads."""
    # 00 10 01 00 11 01 10 00, then 01 11 10 11 00 01 01 00: all eight changes.
    small = "00100100110110000111101100010100"
    pairs = [small[i : i + 2] for i in range(0, 32, 2)]
    changes = {
        (int(b[0]) - int(a[0]), int(b[1]) - int(a[1])) for a, b in pairwise(pairs)
    }
    assert len(changes - {(0, 0)}) == 8
    for used, n in (((0, 1, 2, 3, 4), 5), ((1, 2, 4, 5, 7), 9)):
        table = "".join(
            small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        program = paired_lookup(table)
        assert program is not None
        for row in range(0, 1 << n, 1 if n == 5 else 5):
            stdin = esolangs.encode_inputs("Caballo", [int(c) for c in f"{row:0{n}b}"])
            output = esolangs.run("Caballo", program, stdin=stdin).unwrap().output
            assert esolangs.read_answer("Caballo", output) == table[row], (n, row)


@pytest.mark.parametrize(
    ("name", "chars"),
    # Weights of both signs; before two ignored inputs; residues; one weight.
    [("less", 111), ("trailing", 100), ("fifth", 117), ("majority", 92)],
)
def test_inputs_fold_into_a_signed_sum(name: str, chars: int) -> None:
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "trailing": lambda row: (row >> 4).bit_count() > (row >> 2 & 3).bit_count(),
        "fifth": lambda row: row % 5 == 0,
        "majority": lambda row: row.bit_count() > 3,
    }[name]
    table = "".join(str(int(answer(row))) for row in range(64))
    artifact = esolangs.generate("Caballo", table)
    assert len(artifact.source) == chars
    for row, bit in enumerate(table):
        bits = [row >> (5 - j) & 1 for j in range(6)]
        assert artifact.evaluate(bits).answer == bit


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
