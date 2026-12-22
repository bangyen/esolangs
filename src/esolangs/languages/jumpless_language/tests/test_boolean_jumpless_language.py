"""Tests for the Jumpless Language Boolean generator."""

import esolangs
from esolangs.languages.jumpless_language import interpreter
from esolangs.languages.jumpless_language.generator import jumpless_language
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "1" * 16):
        assert_every_row("Jumpless Language", table)


def test_answers_hold_if_input_is_stored_relative(monkeypatch) -> None:
    """The page leaves an input's relativeness open; flip it, rerun every row."""
    advance = interpreter._advance

    def relative(core, instruction, read, fetch, byte=None):
        core, cells, edits, out = advance(core, instruction, read, fetch, byte)
        if instruction[0] == "Input":
            cells = tuple((cell, (value, False)) for cell, (value, _) in cells)
        return core, cells, edits, out

    monkeypatch.setattr(interpreter, "_advance", relative)
    for table in (*TABLES, "00010111", "1" * 16, "0110100110010110"):
        n = len(table).bit_length() - 1
        artifact = esolangs.generate("Jumpless Language", table)
        for row in range(1 << n):
            bits = [row >> (n - 1 - k) & 1 for k in range(n)]
            assert artifact.evaluate(bits).answer == table[row]


def test_the_minority_table_writes_only_the_odd_entries() -> None:
    assert jumpless_language("0" * 63 + "1").count("\nSet ") < 6 * 6 + 8
    assert "Output |1" in jumpless_language("01")
