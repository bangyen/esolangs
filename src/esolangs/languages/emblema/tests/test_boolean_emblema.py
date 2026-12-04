"""Tests for the Emblema Boolean generator."""

from tests.support.generator_support import evaluate_generated
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_dumps_its_answer(monkeypatch) -> None:
    """Both registers hold the answer at the halt, ignored inputs included."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert evaluate_generated("Emblema", table) == table
    from esolangs.languages.emblema import generator

    with monkeypatch.context() as patch:
        # Copying instead of doubling: the index misses its rows.
        patch.setattr(generator, "_DOUBLE", "{!+!}*!")
        assert evaluate_generated("Emblema", "00010111") != "00010111"
