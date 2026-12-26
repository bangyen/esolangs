"""Malbolge's boolean generator: a source cell per row pair, no initializer."""

from __future__ import annotations

import random
from collections.abc import Sequence

import pytest

import esolangs
from esolangs.exceptions import GeneratorCapError
from esolangs.languages.malbolge import generator as boolean
from esolangs.languages.malbolge.interpreter import (
    _XLAT1,
    _initial_memory,
    prepare_machine,
    run,
)
from esolangs.languages.malbolge.tests.navigation_checks import check_navigation
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.witness_tables import dense, row_bits


class _ReadFirstIO(ScriptedIO):
    def __init__(self, stdin: str, inputs: int) -> None:
        super().__init__(stdin)
        self.inputs = inputs

    def _write(self, value: object) -> None:
        if str(value).strip():
            assert self.reads == self.inputs
        super()._write(value)


def _rows(table: str, rows: Sequence[int] | None = None) -> list[str]:
    """Run the requested rows, requiring every input and leaving the sentinel."""
    n = len(table).bit_length() - 1
    prepared = prepare_machine(boolean.malbolge(table), {})
    outputs = []
    for value in range(1 << n) if rows is None else rows:
        bits = row_bits(value, n)
        io = _ReadFirstIO("".join(f"{bit}" for bit in bits) + "Q", n)
        prepared.run(io)
        assert io.reads == n, (n, value, io.reads)
        assert io.input_char() == ord("Q"), (n, value)
        outputs.append(io.getvalue())
    return outputs


@pytest.mark.medium
def test_wrapping_preserves_loaded_addresses_and_output(
    subtests: pytest.Subtests,
) -> None:
    for table in ["0110", dense(5)]:
        for width in [1, 13, 200]:
            with subtests.test(table=table, width=width):
                plain = boolean.malbolge(table)
                wrapped = esolangs.generate("Malbolge", table, width=width).source
                assert max(map(len, wrapped.splitlines())) <= width
                assert wrapped.replace("\n", "") == plain
                assert len(wrapped) == len(plain) + (len(plain) - 1) // width
                assert _initial_memory(wrapped) == _initial_memory(plain)
                n = len(table).bit_length() - 1
                rows = (
                    range(len(table))
                    if n <= 3
                    else (0, 1, len(table) // 2, len(table) - 1)
                )
                for row in rows:
                    io = ScriptedIO(f"{row:0{n}b}")
                    run(wrapped, io)
                    assert io.getvalue() == table[row]
                    assert io.reads == n


@pytest.mark.weekly
@pytest.mark.cost_evidence(
    "fifteen/sixteen-input digit readout samples both halves of answer pairs"
)
@pytest.mark.parametrize("n", [15, 16])
def test_digit_builds_sampled(n: int) -> None:
    """Every 128th row, offset per arity so both halves of each pair run."""
    table = dense(n)
    rows = range(n - 15, 2**n, 128)
    assert {table[2 * (row // 2) : 2 * (row // 2) + 2] for row in rows} == {
        "00",
        "01",
        "10",
        "11",
    }
    assert _rows(table, rows) == [table[row] for row in rows]


@pytest.mark.medium
def test_unrestricted_cap_executes_seventeen_inputs() -> None:
    """Exercise both shadow walks, all suffixes and the packed source boundary."""
    admitted, refused = construction_boundaries("Malbolge")["unrestricted_cap"]
    table = admitted.table()
    rows = (0, 1, 2, 3, 82016, 82017, 82018, 89100, 89101, 89102, len(table) - 1)
    assert _rows(table, rows) == [table[row] for row in rows]
    with pytest.raises(GeneratorCapError, match="at most 17 inputs"):
        boolean.malbolge(refused.table())


@pytest.mark.medium
def test_packed_joint_pointer_counterexample() -> None:
    """The two individual mutations preserve row 89100; together they halt empty."""
    reference = random.Random(68002).randbytes(16384)
    table = "".join(f"{byte:08b}" for byte in reference)
    program = boolean.malbolge(table)
    assert len(program) == 59049
    for edits, answer in (
        ({}, table[89100]),
        ({29530: 67}, table[89100]),
        ({59036: 36}, table[89100]),
        ({29530: 67, 59036: 36}, ""),
    ):
        source = bytearray(program, "ascii")
        for cell, value in edits.items():
            source[cell] = value
        io = ScriptedIO(f"{89100:017b}")
        run(source.decode("ascii"), io)
        assert io.reads == 17
        assert not io.past_end
        assert io.getvalue() == answer


def test_a_value_meaning_needs_sixteen_characters() -> None:
    """A 16-value set meets every residue's character set; see the proof."""
    indices = [_XLAT1.index(op) for op in "ji*p</vo"]
    witness = {11, 15, 17, 22, 24, 29, 31, 38, 44, 62, 64, 71, 76, 78, 85, 91}
    for h in range(94):
        assert witness & {(i - h) % 94 for i in indices}


def test_the_planner_reaches_its_targets() -> None:
    """Routes with no landing on the way, one or two end where they should."""
    check_navigation()


@pytest.mark.medium
def test_one_input_takes_at_most_1254_commands() -> None:
    """All eight table/row pairs at one input, as docs/proofs/index.md says."""
    language = esolangs.Language("Malbolge")
    steps = []
    for table in ("00", "01", "10", "11"):
        source = language.generate(table).source
        for row in (0, 1):
            stdin = language.encode_inputs([row], truth_table=table)
            vm = language.make_vm(source, stdin=stdin)
            count = 0
            while not vm.halted:
                vm.step()
                count += 1
            assert vm.output == table[row]
            steps.append(count)
    assert max(steps) == 1254


def test_seventeen_inputs_spread_over_44352_words() -> None:
    """The 131,072 (word, slot) pairs are distinct and use 44,352 words."""
    from esolangs.languages.malbolge.generator.packed import _decoder

    pairs = {
        pair
        for primary, spill, slot in _decoder().locations
        for pair in ((primary, 0), (primary, 1), (primary, 2), (spill, slot))
    }
    assert len(pairs) == 1 << 17
    assert len({word for word, _ in pairs}) == 44352
