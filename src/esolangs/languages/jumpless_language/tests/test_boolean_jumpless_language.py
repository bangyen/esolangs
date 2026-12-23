"""Tests for the Jumpless Language Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.jumpless_language.generator import _windowed, jumpless_language
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


def test_the_minority_table_writes_only_the_odd_entries() -> None:
    assert jumpless_language("0" * 63 + "1").count("\nSet ") < 6 * 6 + 8
    assert "Output |0" in jumpless_language("01")


def test_ignored_inputs_share_the_first_ones_cell() -> None:
    """An ignored input past the tenth would otherwise cost another digit."""
    assert jumpless_language("0" * 4096).split("\n")[:12] == ["Input 0"] * 12
    program = jumpless_language("0011" * 1024)  # row bit 1: input 10 alone
    assert program.count("Input 0\n") == 11
    assert program.count("Input 10\n") == 1
    for row in (0, 1, 2, 4095):
        result = esolangs.run("Jumpless Language", program, stdin=f"{row:012b}")
        assert result.unwrap().output == str(row >> 1 & 1)


@pytest.mark.parametrize("b", [1, 2, 3])
def test_windowed_table_answers_every_row(b: int) -> None:
    """Each block width answers, with an ignored input, on majority 1."""
    rng = random.Random(b)
    n = 6
    core = "".join(rng.choice("01") for _ in range(1 << (n - 1)))
    ignored = "".join(core[(row >> 1 & ~0b11) | (row & 0b11)] for row in range(1 << n))
    ones = "".join("1" if rng.random() < 0.8 else "0" for _ in range(1 << n))
    for table in (ignored, ones):
        kept = essential_inputs(table, n)
        program = _windowed(read_at(table, kept, n), n, kept, b)
        for row in range(1 << n):
            bits = row_bits(row, n)
            stdin = esolangs.encode_inputs("Jumpless Language", bits, truth_table=table)
            result = esolangs.run("Jumpless Language", program, stdin=stdin).unwrap()
            assert result.output == table[row], (table, row)
            assert result.input_reads == n
