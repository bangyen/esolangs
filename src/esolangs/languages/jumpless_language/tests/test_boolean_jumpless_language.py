"""Tests for the Jumpless Language Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.jumpless_language import interpreter
from esolangs.languages.jumpless_language.generator import _windowed, jumpless_language
from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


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


@pytest.mark.parametrize("stored", ["absolute", "relative"])
@pytest.mark.parametrize("b", [1, 2, 3])
def test_windowed_table_answers_every_row(b: int, stored: str, monkeypatch) -> None:
    """Each block width answers, with an ignored input, on majority 1, and
    whichever way Input stores its value."""
    if stored == "relative":
        advance = interpreter._advance

        def stored_relative(core, instruction, read, fetch, byte=None):
            core, cells, edits, out = advance(core, instruction, read, fetch, byte)
            if instruction[0] == "Input":
                cells = tuple((cell, (value, False)) for cell, (value, _) in cells)
            return core, cells, edits, out

        monkeypatch.setattr(interpreter, "_advance", stored_relative)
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
