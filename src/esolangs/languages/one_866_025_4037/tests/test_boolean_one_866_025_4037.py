"""Tests for the 1-866-025-4037 Boolean generator."""

import pytest

from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert_every_row("1-866-025-4037", table)
    from esolangs.languages.one_866_025_4037 import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("1-866-025-4037", "0011")
