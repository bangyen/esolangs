"""Tests for the Sonata Boolean generator."""

import pytest

import esolangs
from esolangs import run
from esolangs.languages.sonata import generator as boolean
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.answer_pairs import answer_tokens, pair_problems
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        program = esolangs.generate("Sonata", table).source
        assert_every_row("Sonata", table, program=program)


@pytest.mark.medium
def test_rows_in_symbols_answer() -> None:
    """The stored table gives way to symbols of several rows from ten inputs."""
    language = esolangs.Language("Sonata")
    for witness in construction_boundaries("Sonata")["stored_to_packed_lookup"]:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert ("u_I^s->^suu_I" in artifact.source) == (n == 10)
        assert_saved_rows(language, artifact, table, range(0, len(table), 7))


@pytest.mark.medium
@pytest.mark.parametrize("size", boolean._SIZES)
def test_every_symbol_size_answers_every_row(size: int) -> None:
    """The last symbol is filled up at n=5, but by no size that divides 32."""
    for n, table in ((3, "01101000"), (5, "01101001101101010011101000010111")):
        bits = boolean._bits(n)
        program = boolean._packed(table, size, bits, bits)
        for row, answer in enumerate(table):
            output = run("Sonata", program, stdin=f"{row:0{n}b}").unwrap().output
            assert output == f"={answer}"


def test_the_index_counts_the_row_in_ones() -> None:
    """Each row strips to its own entry, the input taken whole or bit by bit."""
    n = 5
    for setup in (boolean._ANY, boolean._bits(n)):
        for one in range(1 << n):
            table = "".join("01"[row == one] for row in range(1 << n))
            program = boolean._RULES.format(
                bits=setup, kept=setup, stored=table, pairs=""
            )
            for row in range(1 << n):
                output = run("Sonata", program, stdin=f"{row:05b}").unwrap().output
                assert output == f"={int(row == one)}"


def test_a_pair_a_symbol_answers_every_row() -> None:
    """The last input answers for 01, and indexes 10."""
    bits = boolean._bits(3)
    for value in range(256):
        table = f"{value:08b}"
        program = boolean._paired(table, bits, bits)
        for row, answer in enumerate(table):
            output = run("Sonata", program, stdin=f"{row:03b}").unwrap().output
            assert output == f"={answer}"


def _check_constants() -> None:
    from esolangs.languages.sonata.interpreter import _Machine

    language = esolangs.Language("Sonata")
    for witness in construction_boundaries(language.name)["two_input_constant_guard"]:
        table = witness.table()
        artifact = language.generate(table)
        assert ("0^a->=1\n1^a" in artifact.source) == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, _options, program in constant_programs("Sonata", range(1, 13)):
        assert len(program) == (16 if n == 2 else 2 * n + 5)
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            output = run("Sonata", program, stdin=f"{row:0{n}b}").unwrap().output
            assert output == f"={bit}"
        invalid = "0" * (n + 1)
        assert run("Sonata", program, stdin=invalid).unwrap().output == invalid
    total_chars = total_steps = 0
    for value in range(256):
        table = f"{value:08b}"
        program = esolangs.generate("Sonata", table).source
        total_chars += len(program)
        for row in range(8):
            io = ScriptedIO(f"{row:03b}")
            machine = _Machine(program, io)
            while not machine.halted:
                machine.step()
                total_steps += 1
            assert io.getvalue() == f"={table[row]}"
    # Rows take two steps; a few tables walk.
    assert (total_chars, total_steps) == (10392, 4096)


def test_the_bare_answers_broke_the_one_pair_rule(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control for the one-pair census: 9d3df0a55 wrote = before the
    answer at n=1 only and printed it bare from n=2, which the exact pattern
    cannot read.
    """
    before: list[tuple[int, esolangs.ProgramSource]] = [
        (1, "0->=1\n^a->=0\n"),
        (1, "1->=1\n^a->=0\n"),
        (2, "01->1\n10->1\n^a^b->0\n"),
        (3, "^a^b^c->0\n"),
    ]
    assert pair_problems("Sonata", answer_tokens(monkeypatch, "Sonata", before))
