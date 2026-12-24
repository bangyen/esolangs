"""Tests for the cheeseburger Boolean generator."""

import random

import pytest

import esolangs
from esolangs.languages.cheeseburger.generator import _lookup, cheeseburger
from tests.support.generator_support import (
    assert_every_row,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


def test_every_row_prints_its_answer() -> None:
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("cheeseburger", table)


@pytest.mark.parametrize("b", [0, 1, 2])
@pytest.mark.parametrize("high", [0, 1, 2])
def test_each_layout_answers_every_row(b: int, high: int) -> None:
    """Windows of 2^b answers, chunks named by ``high`` inputs, one repeated."""
    rng = random.Random(10 * b + high)
    quarter = ["".join(rng.choice("01") for _ in range(8)) for _ in range(3)]
    table = "".join([quarter[0], quarter[1], quarter[0], quarter[2]])
    weights = (16, 8, 4, 2, 1)
    program = _lookup(table, 5, [0, 1, 2, 3, 4], weights, b, high)
    for row, answer in enumerate(table):
        stdin = "".join(map(str, row_bits(row, 5)))
        result = esolangs.run("cheeseburger", program, stdin=stdin).unwrap()
        assert result.output == answer, row


def test_equal_chunks_are_stored_once() -> None:
    rng = random.Random(0)
    chunks = ["".join(rng.choice("01") for _ in range(256)) for _ in range(8)]
    shared = cheeseburger("".join(chunks[:4] * 2))
    assert len(shared) < 0.7 * len(cheeseburger("".join(chunks)))


def test_signed_weights_answer_every_row() -> None:
    """A comparison, an equality and a residue, with an ignored input before."""
    pairs = [(a, b) for a in range(4) for b in range(4)]
    for answers in (
        [a < b for a, b in pairs],
        [a == b for a, b in pairs],
        [(4 * a + b) % 5 == 0 for a, b in pairs],
    ):
        table = "".join(str(int(answer)) for answer in answers)
        assert_every_row("cheeseburger", table * 2)
        assert len(cheeseburger(table)) == 365  # 0s add for the negative weights
