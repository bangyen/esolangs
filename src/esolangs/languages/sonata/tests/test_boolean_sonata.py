"""Tests for the Sonata Boolean generator."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.machine import Machine
from esolangs.languages.sonata.generator import _walk
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.proofs.measurement import measure
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import dense, row_bits


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        n = len(table).bit_length() - 1
        program = esolangs.generate("Sonata", table).source
        assert "0_I->%0_I" not in program
        # Exact-length rules leave a wrong-length binary input unanswered.
        invalid = "0" * (n + 1)
        assert run("Sonata", program, stdin=invalid).unwrap().output == invalid
        assert_every_row("Sonata", table, program=program)


def test_a_walk_past_52_states_names_none_after_a_bit() -> None:
    """States 52 and 53 were named 0 and 1, so half this counter's rows broke."""
    n, states = 7, 60
    moves = (*range(1, states), 0), (*range(7, states), *range(7))
    at = [50]
    for _ in range(n):
        at = [moves[bit][state] for state in at for bit in (0, 1)]
    answers = tuple(state % 5 < 2 for state in range(states))
    program = _walk(Machine(moves, answers, 50), n)
    for row, state in enumerate(at):
        found = run("Sonata", program, stdin=f"{row:07b}").unwrap().output
        assert found.endswith(str(int(answers[state])))


def test_pair_table_prints_its_answer() -> None:
    """Seven essential bits store a char per row pair (all four symbols)."""
    language = esolangs.Language("Sonata")
    for witness in construction_boundaries("Sonata")["doubling_to_paired_lookup"]:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert ("@#b_T0->=1" in artifact.source) == (n == 7)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row in range(len(table)):
            result = prepared.evaluate(row_bits(row, n))
            assert result.answer == table[row]
            assert result.observation.input_position == n


@pytest.mark.medium
def test_block_symbols_unpack_to_their_rows() -> None:
    """Both block widths answer plain, folded and projected tables."""
    from esolangs.languages.sonata.generator import _UNPACK, _blocked, sonata
    from esolangs.languages.sonata.interpreter import prepare_machine

    n = 11
    half = dense(n - 1)
    leaf = ("", list(range(n)), list(range(n)), dense(n))
    programs = [(program, dense(n)) for program in _blocked([leaf], [])]
    shaped = ("0" * len(half) + half, "".join(bit * 2 for bit in half))
    programs += [(sonata(table), table) for table in shaped]
    rng = random.Random(0)
    for program, table in programs:
        assert _UNPACK in program
        plan = prepare_machine(program, {})
        for row in rng.sample(range(1 << n), 64):
            io = ScriptedIO(f"{row:0{n}b}")
            plan.run(io)
            assert io.getvalue() == f"={table[row]}"
        for invalid in ("0" * (n - 1), "1" * (n + 1)):
            io = ScriptedIO(invalid)
            plan.run(io)
            assert io.getvalue() == invalid


def _check_constants() -> None:
    # Row rules take n <= 4, so the analyses are witnessed at n = 5.
    parity = "0110100110010110"
    flipped = parity.translate(str.maketrans("01", "10"))
    # The state walk rests on neither analysis, and is shorter than both routes.
    with patch("esolangs.languages.sonata.generator.machine", return_value=None):
        assert_analysis_complement("Sonata", "symmetric_outputs", parity + flipped)
        assert_analysis_complement("Sonata", "read_at", "0010001000100010" * 2)
    from esolangs.languages.sonata.interpreter import _Machine

    language = esolangs.Language("Sonata")
    for witness in construction_boundaries(language.name)["two_input_constant_guard"]:
        table = witness.table()
        artifact = language.generate(table)
        assert artifact.source.startswith("0^a->=1\n1^a") == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n, bit, _options, program in constant_programs("Sonata", range(1, 13)):
        assert len(program) == (16 if n == 2 else 2 * n + 5)
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            io = ScriptedIO(f"{row:0{n}b}")
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            for _ in range(2):
                machine.step()
                written.sample(machine.workspace_snapshot())
            assert machine.halted
            assert io.getvalue() == "=" + bit
            assert written.bits == 8 * max(n, 2) + 2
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
            assert io.getvalue() == "=" + table[row]
    # 254 minority-row programs, s-vars for ignored inputs, two 11-char constants;
    # 2 steps a row.
    assert (total_chars, total_steps) == (8384, 4096)


@pytest.mark.medium
def test_projection_mask_avoids_the_unicode_name_boundary() -> None:
    from esolangs.languages.sonata.generator import _MASK_FROM, _masked_program
    from esolangs.languages.sonata.interpreter import prepare_machine

    n = _MASK_FROM
    source = _masked_program(n, [0, n - 1], "0110")
    assert len(source) == n + 4 + 1724
    plan = prepare_machine(source.encode("utf-8").decode("utf-8"), {})
    middle = "01" * (n // 2 - 1) + "1"
    assert len(middle) == n - 2
    for first in "01":
        for last in "01":
            io = ScriptedIO(first + middle + last)
            plan.run(io)
            assert io.getvalue() == f"={int(first != last)}"
    for malformed in (middle, "00" + middle + "0"):
        io = ScriptedIO(malformed)
        plan.run(io)
        assert not io.getvalue().startswith("=")


def test_public_generator_switches_to_masks(monkeypatch: pytest.MonkeyPatch) -> None:
    from esolangs import Language
    from esolangs.languages.sonata import generator

    monkeypatch.setattr(generator, "_MASK_FROM", 3)
    language = Language("Sonata")
    for table in ("00000000", "01100110", "01101001"):
        source = language.generate(table).source
        for row, answer in enumerate(table):
            assert (
                language.run(source, stdin=f"{row:03b}").unwrap().output == f"={answer}"
            )


def test_public_generator_switches_to_masks_for_nonconstant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An n=5 non-constant table takes the masked path past the row rules."""
    from esolangs import Language
    from esolangs.languages.sonata import generator

    monkeypatch.setattr(generator, "_MASK_FROM", 3)
    # The state walk is shorter than either mask program.
    monkeypatch.setattr(generator, "machine", lambda _: None)
    language = Language("Sonata")
    # Past the row-rule band (n <= 4), so this reaches the second
    # `n >= _MASK_FROM` arm that the n=3 tables above never take.
    for table, entries in (("0" * 16 + "1" * 16, 2), ("0110" + "0" * 28, 32)):
        source = language.generate(table).source
        assert len(source) == entries + 5 + 161
        for row, answer in enumerate(table):
            result = language.run(source, stdin=f"{row:05b}").unwrap()
            assert result.output == f"={answer}"


def test_one_rule_per_row_answers_in_two_steps() -> None:
    """Rewriting has no locality floor: steps trade against (n+3)T source."""
    table = "0110100110010110"
    rules = "\n".join(f"{row:04b}->={bit}" for row, bit in enumerate(table))
    for row, bit in enumerate(table):
        stdin = esolangs.encode_inputs("Sonata", row_bits(row, 4), truth_table=table)
        output = run("Sonata", rules, stdin=stdin).observation.output
        assert esolangs.read_answer("Sonata", output) == bit
    assert measure("Sonata", table, program=rules)[0] == 2
