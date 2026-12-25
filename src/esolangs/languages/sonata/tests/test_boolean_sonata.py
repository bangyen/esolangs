"""Tests for the Sonata Boolean generator."""

import pytest

import esolangs
from esolangs import run
from esolangs.languages.sonata.generator import _UNPACK
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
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
        n = len(table).bit_length() - 1
        program = esolangs.generate("Sonata", table).source
        # Exact-length rules leave a wrong-length binary input unanswered.
        invalid = "0" * (n + 1)
        assert run("Sonata", program, stdin=invalid).unwrap().output == invalid
        assert_every_row("Sonata", table, program=program)


@pytest.mark.medium
def test_four_rows_a_symbol_answer() -> None:
    """The stored table gives way to symbols of four rows from nine inputs."""
    language = esolangs.Language("Sonata")
    for witness in construction_boundaries("Sonata")["stored_to_blocked_lookup"]:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert (_UNPACK in artifact.source) == (n == 9)
        assert_saved_rows(language, artifact, table, range(0, len(table), 7))
        for invalid in ("0" * (n - 1), "1" * (n + 1)):
            assert run("Sonata", artifact.source, stdin=invalid).unwrap().output == (
                invalid
            )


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
            assert output[-1] == bit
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
            assert io.getvalue()[-1] == table[row]
    # Rows take two steps; a few tables walk.
    assert (total_chars, total_steps) == (10392, 4096)
