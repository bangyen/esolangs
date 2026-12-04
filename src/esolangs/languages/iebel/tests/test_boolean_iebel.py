"""Tests for the IEBEL Boolean generator."""

import pytest

import esolangs
from esolangs.languages.iebel.generator import _chains
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        assert_every_row("IEBEL", table)


def _check_constants() -> None:
    assert_analysis_complement("IEBEL", "decision_layers")
    from esolangs.languages.iebel.interpreter import _Machine

    language = esolangs.Language("IEBEL")
    witnesses = construction_boundaries(language.name)[
        "constant_read_initialization_cutoff"
    ]
    for witness in witnesses:
        n, table = witness.arity, witness.table()
        artifact = language.generate(table)
        assert artifact.source.splitlines()[0] == ("0 49 -3" if n == 7 else "0 0 -3")
        assert_saved_rows(
            language, artifact, table, (0, 1, len(table) // 2, len(table) - 1)
        )

    for n in range(1, 13):
        for bit in "01":
            commands = n + (1 if n <= 7 else 2)
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("IEBEL", bit * (1 << n), **options).source
                peak = 0
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    stdin = esolangs.encode_inputs(
                        "IEBEL", list(map(int, f"{row:0{n}b}"))
                    )
                    io = ReadFirstIO(stdin + "Q", expected=n)
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, commands, written=written)
                    assert steps == commands
                    assert io.getvalue() == bit
                    assert io.past_end == 0
                    peak = max(peak, written.bits)
                    assert written.bits == 266 + commands.bit_length() + n.bit_length()
                    assert io.input_char() == ord("Q")
    assert three_input_corpus_size("IEBEL") == 26774


@pytest.mark.parametrize("n", [1, 2, 3, pytest.param(4, marks=pytest.mark.medium)])
def test_exhaustive_size(n: int) -> None:
    check_exhaustive_size("IEBEL", n)


@pytest.mark.parametrize("n", [5, 6, 10, 15])
def test_numbered_blocks_force_distinct_jumps(n: int) -> None:
    from esolangs.languages.iebel.tests.resource_witnesses import numbered_blocks

    table, count = numbered_blocks(n)
    language = esolangs.Language("IEBEL")
    program = language.generate(table)
    chain = _chains(table, n)
    targets = {
        int(target)
        for a, b, target in map(str.split, chain.splitlines())
        if a == "2" and b in {"1", "3"}
    }
    assert len(targets) >= count - 1
    assert len(chain) >= 12 * (count - 1) + sum(
        len(str(i)) for i in range(2, count + 1)
    )
    width = len(table) // count
    assert_saved_rows(
        language, program, table, (0, width, 2 * width - 1, len(table) - 1)
    )


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 7, 10, 12, 16])
def test_read_and_jump_maxima_are_attained_together(n: int) -> None:
    from esolangs.languages.iebel.tests.formulas import scaling_terms
    from esolangs.languages.iebel.tests.resource_witnesses import jump_table

    table = jump_table(n)
    language = esolangs.Language("IEBEL")
    artifact = language.generate(table)
    chain = _chains(table, n)
    lines = chain.splitlines()
    targets = [int(line.split()[-1]) for line in lines[2:]]
    counts = scaling_terms(n, "")
    assert lines.count("2 2 -3") == counts["B"]
    assert sum(target >= 0 for target in targets) == counts["J"]
    if n in (5, 6, 10):
        assert len(chain) == {5: 342, 6: 587, 10: 5151}[n]
    assert_saved_rows(
        language, artifact, table, (table.index("0"), table.index("1"), len(table) - 1)
    )


@pytest.mark.parametrize(("n", "peak"), [(7, 281), (12, 286)])
def test_chain_workspace_uses_the_actual_halt_address(n: int, peak: int) -> None:
    from esolangs.languages.iebel.interpreter import _Machine
    from esolangs.languages.iebel.tests.resource_witnesses import jump_table

    table = jump_table(n)
    program = _chains(table, n)
    for row in (table.index("0"), table.index("1")):
        io = ReadFirstIO(f"{row:0{n}b}", expected=n)
        machine = _Machine(program, io)
        written = WrittenState(machine.workspace_snapshot())
        count_steps(machine, 3 * n + 2, written=written)
        assert io.getvalue() == table[row]
        assert written.bits == peak


def test_jump_counts_cover_every_small_layout() -> None:
    from esolangs.languages.iebel.generator import iebel
    from esolangs.languages.iebel.tests.formulas import scaling_terms

    for n in (1, 2, 3):
        rows = 1 << n
        counts = scaling_terms(n, "")
        for mask in range(1, (1 << rows) - 1):
            lines = iebel(f"{mask:0{rows}b}").splitlines()
            assert lines.count("2 2 -3") <= counts["B"]
            assert sum(int(line.split()[-1]) >= 0 for line in lines[2:]) <= counts["J"]


def test_chain_head_digit_discounts() -> None:
    from esolangs.languages.iebel.tests.formulas import scaling_terms

    for n in range(1, 17):
        counts = scaling_terms(n, "")
        reads, jumps = counts["B"], counts["J"]
        digits = len(str(reads + jumps + 5))
        address = 2
        discount = 0
        for i in range(jumps - reads + 1):
            address += 2 * (n + 1 - i.bit_length())
            discount += max(0, digits - len(str(address)))
        assert discount <= counts["D"] <= discount + 6
        if n == 10:
            assert (discount, counts["D"]) == (5, 7)
