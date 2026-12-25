"""Tests for the Jumpless Language Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.languages.jumpless_language.generator import (
    _looked_up,
    _summed,
    _windowed,
)
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


def _answers(program: str, table: str) -> None:
    n = len(table).bit_length() - 1
    for row, answer in enumerate(table):
        ran = esolangs.run("Jumpless Language", program, stdin=f"{row:0{n}b}").unwrap()
        assert (ran.output, ran.input_reads) == (answer, n), (table, row)


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_every_table_form_answers(seed: int) -> None:
    """Each form answers alone, on ones and zeros in the majority, inputs ignored."""
    rng = random.Random(seed)
    core = "".join(rng.choice("0001") for _ in range(32))
    shared = "".join(str(int(row.bit_count() > 3)) for row in range(64))
    ends = "".join(bit * 2 for bit in core), core * 2, "1" * 60 + "0" * 4
    for table in (*ends, shared):
        lookup = input_weights(table, 6)
        programs = [_looked_up(lookup), _windowed(lookup), _summed(lookup)]
        if table != shared:
            programs = programs[:2]
        for program in programs:
            assert program is not None
            _answers(program, table)
