"""Tests for the cheeseburger Boolean generator."""

from tests.support.generator_support import (
    assert_every_row,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("cheeseburger", table)
