"""Tests for the Quassaunt Boolean generator."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.quassaunt import generator
from esolangs.languages.quassaunt.generator import _BIND_BYTES, quassaunt
from esolangs.languages.quassaunt.interpreter import _Machine, run
from esolangs.languages.quassaunt.tests.formulas import _chars
from esolangs.languages.quassaunt.tests.resource_witnesses import balanced_size_witness
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    evaluate_generated,
    measure_run,
)

#: Every one- and two-input table; a diagram's sharing bugs show here first.
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Quassaunt", table)


def test_equal_subtables_share_one_node() -> None:
    from esolangs.generation.helpers import short_name

    assert_analysis_complement("Quassaunt", "subtree_ids")
    assert generator.short_name is short_name
    with patch.object(
        generator,
        "short_name",
        side_effect=lambda index, alphabet: short_name(min(index, 3), alphabet),
    ) as aliased:
        assert evaluate_generated("Quassaunt", "0011") == "0000"
        assert aliased.called
    # Parity: one node per (level, parity), not one per row prefix.
    from esolangs.languages.quassaunt.proof_formulas import execution_terms

    parity = generator.quassaunt("0110100110010110")
    assert (
        parity.count("%%Ifdisjoint") == 2
    )  # One in the loader, one in the dispatcher.
    assert execution_terms(4, parity)["D"] == 7
    _check_store_loop()


@pytest.mark.medium
def test_balance_cuts_words_wider_than_the_square() -> None:
    """A balanced form is narrower than the default's longest word."""
    language = esolangs.Language("Quassaunt")
    for witness in construction_boundaries(language.name)["compact_balance_word_cut"]:
        table = witness.table()
        default = language.generate(table).source
        with patch.object(generator, "_cut", wraps=generator._cut) as cut:
            balanced = language.generate(table, balance=True)
        # Parity's longest word is a node body; random n=16's is a packed chunk.
        assert cut.called
        assert max(map(len, balanced.source.splitlines())) < max(
            map(len, default.split())
        )
        assert_saved_rows(language, balanced, table, (0, 1, len(table) - 1))


@pytest.mark.parametrize("n", [1, 3, 8, 12])
@pytest.mark.parametrize("bit", "01")
def test_constants_read_every_input(n: int, bit: str) -> None:
    program = generator.quassaunt(bit * (1 << n))
    if n == 8:
        assert len(program) == 116
    for stdin in ("0" * n, "1" * n, ("01" * n)[:n]):
        io = ScriptedIO(stdin + "Q")
        run(program, io)
        assert io.getvalue() == bit
        assert io.input_char() == ord("Q")


def _check_store_loop() -> None:
    from checks.certification.resource_evidence import resource_bounds

    bounds = resource_bounds("Quassaunt")
    execution = bounds["execution"].formula
    workspace = bounds["workspace"].formula

    table = "00110110"
    baseline_steps = {}
    for options in ({}, {"width": 1}, {"balance": True}):
        program = esolangs.generate("Quassaunt", table, **options).source
        for row in (0, 1, 7):
            io = ReadFirstIO(f"{row:03b}Q", expected=3)
            machine = _Machine(program, io)
            steps, measured = measure_run(machine)
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_char() == ord("Q")
            assert not machine.globals["##Errormessage"]
            assert machine.globals["[_x]"] == frozenset({""})
            assert steps <= execution(3, program)
            if "@@[_step]" in program.split():
                assert steps == execution(3, program) - row.bit_count()
                assert measured.bits <= workspace(3, program)
            else:
                assert measured.bits == workspace(3, program)
            if not options:
                baseline_steps[row] = steps
            else:
                assert steps == baseline_steps[row] + 2 * program.split().count(
                    "%%Concatenate"
                )
    assert sum(len(generator.quassaunt(f"{v:08b}")) for v in range(256)) == 214848


@pytest.mark.medium
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("Quassaunt")


@pytest.mark.medium
@pytest.mark.parametrize("n", [8, 9, 12, 16])
def test_balanced_size_witness_runs(n: int) -> None:
    table = balanced_size_witness(n)
    program = esolangs.generate("Quassaunt", table)
    assert len(program.source) == _chars(n, "")
    for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
        stdin = esolangs.encode_inputs("Quassaunt", list(map(int, f"{row:0{n}b}")))
        assert (
            esolangs.run("Quassaunt", program.source, stdin=stdin).unwrap().output
            == table[row]
        )


@pytest.mark.parametrize("ignored", [None, 0, 12])
def test_byte_symbols_answer_from_twelve_inputs(ignored: int | None) -> None:
    """The table holds every byte value."""
    n = 13 if ignored is not None else 12
    rng = random.Random(12)
    cells = [*range(256), *(rng.randrange(256) for _ in range(256))]
    rows = "".join(f"{cell:08b}" for cell in rng.sample(cells, 512))
    table = rows
    if ignored is not None:
        low = n - 1 - ignored
        table = "".join(
            rows[(row >> low + 1 << low) | row & (1 << low) - 1]
            for row in range(1 << n)
        )
    program = quassaunt(table)
    assert _BIND_BYTES in program
    for row in (0, (1 << n) - 1, *rng.sample(range(1 << n), 6)):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(program, io)
        for _ in range(20_000):
            if machine.halted:
                break
            machine.step()
        assert machine.halted
        assert io.getvalue() == table[row]
