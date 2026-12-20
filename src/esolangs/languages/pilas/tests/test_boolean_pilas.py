"""Tests for the Pilas Boolean generator."""

import random

import pytest

import esolangs
from esolangs.languages.pilas.generator import pilas
from esolangs.languages.pilas.interpreter import _Machine, run
from esolangs.languages.pilas.lookup import _entries, _program
from esolangs.languages.pilas.proof_formulas import (
    execution_terms,
    scaling_chars,
    workspace_terms,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.execution import run_observed
from tests.support.generator_support import three_input_corpus_size
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_shared_route()
        n = len(table).bit_length() - 1
        if table == "01101001":
            assert three_input_corpus_size("Pilas") == 19276

        class ReadFirstIO(ScriptedIO):
            inputs = n

            def _write(self, value):
                assert self.progress() == self.inputs
                super()._write(value)

        program = esolangs.generate("Pilas", table).source
        for row in range(len(table)):
            bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
            stdin = esolangs.encode_inputs("Pilas", bits)
            got = run_observed("Pilas", program, stdin=stdin, timeout=5).output
            io = ReadFirstIO(stdin + "7")
            run(program, io)
            assert io.getvalue() == table[row]
            assert io.progress() == n
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            # The answer as the contract reads it, not the raw output.
            assert esolangs.read_answer("Pilas", got) == table[row], (table, row)


def _check_constants() -> None:
    assert_analysis_complement("Pilas", "subtree_ids")
    for n in range(1, 13):
        keep = min(
            n, max(0, (3 * n + 10 - (3 * n + 10).bit_length() - n.bit_length()) // 6)
        )

        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Pilas", bit * (1 << n), **options).source
                if not options:
                    assert len(program) == 3 * n + 13 - 2 * keep + 2 * int(bit)
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    stdin = esolangs.encode_inputs(
                        "Pilas", list(map(int, f"{row:0{n}b}"))
                    )
                    io = ReadFirstIO(stdin + "7", expected=n)
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 1999, written=written)
                    assert machine.state.stks[0] == tuple(
                        48 + value for value in list(map(int, f"{row:0{n}b}"))[:keep]
                    )
                    assert io.getvalue() == bit
                    assert io.past_end == 0
                    assert io.input_char() == ord("7")
                    if not options:
                        assert steps == 4 * n - 2 * keep + 15 + 4 * int(bit)
                        assert (
                            written.bits
                            <= 6 * keep
                            + 14
                            + (3 * n + 10).bit_length()
                            + n.bit_length()
                        )
                        assert written.bits <= 3 * n + 24


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each move counts."""
    from esolangs.languages.pilas.shared import shared_bounds, shared_pilas
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow

    table = mod3_narrow(16)
    program = esolangs.generate("Pilas", table).source
    assert program == shared_pilas(table)
    assert len(program) == 547
    for row in range(0, 1 << 16, 1021):
        stdin = esolangs.encode_inputs("Pilas", list(map(int, f"{row:016b}")))
        io = ScriptedIO(stdin)
        run(program, io)
        assert io.getvalue() == table[row], row
    for table in ("0110", "1000", "00100111", mod3_narrow(4), "1101001101101101"):
        program = shared_pilas(table)
        assert program is not None
        assert shared_bounds(program) == measure(
            "Pilas", table, written=True, program=program
        )
    # Positive control: without its last move "1000" misanswers a row.
    program = shared_pilas("1000")
    assert program is not None
    last = program.rindex(":", 0, program.rindex("{"))
    cut = program[:last] + program[program.rindex("}") + 1 :]
    answers = ""
    for row in range(4):
        io = ScriptedIO(esolangs.encode_inputs("Pilas", [row >> 1, row & 1]))
        run(cut, io)
        answers += io.getvalue()
    assert answers != "1000"


@pytest.mark.parametrize("m", [1, 3])
def test_lookup_answers_at_every_block_width(m: int) -> None:
    """Counted and uncounted blocks, with an ignored input in each phase."""
    core = "".join(random.Random(m).choices("01", k=64))
    parts = _entries(core, m)
    for ignored in (None, 0, 3, 6):
        weights = [1] * 6
        if ignored is not None:
            weights.insert(ignored, 0)
        for q in range(7 - m):
            program = _program(parts, tuple(weights), q, m)
            if program is None:  # a one-digit pass is too short for line two
                assert (q, m) == (0, 1)
                continue
            for row in random.Random(q).sample(range(64), 12):
                bits = list(map(int, f"{row:06b}"))
                if ignored is not None:
                    bits.insert(ignored, q & 1)
                io = ScriptedIO(esolangs.encode_inputs("Pilas", bits))
                run(program, io)
                assert io.getvalue() == core[row], (ignored, q, row)


def test_lookup_length_is_the_table_free_worst_and_its_bounds_are_exact() -> None:
    from tests.proofs.measurement import measure

    for n in (5, 7):
        table = "".join(random.Random(n).choices("01", k=1 << n))
        program = pilas(table)
        assert len(program) == scaling_chars(n)
        terms = (execution_terms(n, program)["E"], workspace_terms(n, program)["W"])
        assert measure("Pilas", table, written=True, program=program) == terms
