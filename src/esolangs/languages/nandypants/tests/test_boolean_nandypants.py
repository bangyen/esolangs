"""Tests for the Nandypants Boolean generator."""

import pytest

from esolangs.languages.nandypants import generator
from tests.support.generator_support import assert_every_row, three_input_corpus_size
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import dense


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Nandypants", table)
    assert three_input_corpus_size("Nandypants") == 16162


def test_the_marker_banks_answer_every_row() -> None:
    """Eight inputs read of nine, one ignored mid-stream: the marker route wins."""
    inner = dense(8)
    table = "".join(inner[row >> 5 << 4 | row & 15] for row in range(512))
    used = generator.essential_inputs(table, 9)
    assert used == [0, 1, 2, 3, 5, 6, 7, 8]
    assert generator.nandypants(table) == generator._marker(table, 9, used)
    assert_every_row("Nandypants", table)
