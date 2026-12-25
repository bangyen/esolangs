"""Dimensional generator tests."""

from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.dimensional import generator as boolean
from esolangs.languages.dimensional.generator import dimensional
from esolangs.languages.dimensional.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import witnesses


@pytest.mark.parametrize("n", [1, 2, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_into_scratch_and_prints_a_fresh_literal(
    n: int, bit: str
) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    programs = [
        esolangs.generate("Dimensional", table, width=w).source for w in (None, 1, 20)
    ]
    programs.append(esolangs.generate("Dimensional", table, balance=True).source)
    for program in programs:
        for row in range(1 << n):
            io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\nextra")
            machine = _Machine(program, io)
            for _ in range(1000):
                if machine.halted:
                    break
                machine.step()
            assert machine.halted
            assert (io.getvalue(), io.reads) == (bit, n)


@pytest.mark.medium
def test_bare_axis_leaves_execute_all_small_tables() -> None:
    language = esolangs.Language("dimensional")
    cases = construction_boundaries(language.name)["width_one_bare_axis_cutoff"]
    for witness in cases:
        table = witness.table()
        with patch.object(
            boolean, "_dimensional_bare", wraps=boolean._dimensional_bare
        ) as route:
            artifact = language.generate(table, width=1)
        assert route.call_count == int(witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n in range(1, 4):
        for table in witnesses(n):
            program = esolangs.generate("Dimensional", table, width=1).source
            assert max(map(len, program.splitlines())) == (1 if n <= 2 else 2)
            for row, expected in enumerate(table):
                io = ScriptedIO("\n".join(format(row, f"0{n}b")))
                machine = _Machine(program, io)
                for _ in range(10_000):
                    if machine.halted:
                        break
                    machine.step()
                assert machine.halted
                assert (io.getvalue(), io.reads) == (expected, n)
    # Ignored inputs paint nothing: 0011 ignores the second, 0101 the first.
    xor = len(dimensional("0110", 1))
    assert len(dimensional("0011", 1)) < xor
    assert len(dimensional("0101", 1)) < xor


class TestDimensional:
    def test_the_tree_gives_way_to_bytes(self) -> None:
        language = esolangs.Language("Dimensional")
        for witness in construction_boundaries("Dimensional")["tree_to_byte_lookup"]:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            assert (boolean._HALVE in artifact.source) == (n == 4)
            assert_saved_rows(language, artifact, table, range(len(table)))


@pytest.mark.parametrize(
    "skips", [["", "", "", "", "", ""], ["d", "", "d", "", "d", "d"]]
)
def test_a_chain_of_bytes_answers_every_row(skips: list[str]) -> None:
    # The route ships from 13 inputs; a byte of 0 names dimension 0.
    table = "00000000" + "0110100111010001" + "00000000"
    program = boolean._chained(table, skips)
    assert program is not None
    for row, answer in enumerate(table):
        bits = "".join(
            "1" * len(s) + b for s, b in zip(skips, f"{row:05b}#", strict=True)
        )
        io = ScriptedIO("\n".join(bits.rstrip("#")) + "\n")
        machine = _Machine(program, io)
        while not machine.halted:
            machine.step()
        assert io.getvalue() == answer


def _check_constants() -> None:
    for n, bit, options, program in constant_programs("Dimensional", range(1, 13)):
        if not options:
            assert len(program) == n + 3
        if options == {"width": 1}:
            assert max(map(len, program.splitlines())) == (1 if n <= 2 else 2)
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs(
                "Dimensional", list(map(int, f"{row:0{n}b}"))
            )
            io = ReadFirstIO(stdin + "\n7\n", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 1999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_num() == 7
            if not options:
                assert steps == n + 2
            assert (
                written.bits == 6 + len(program).bit_length() + (2 * n - 1).bit_length()
            )
