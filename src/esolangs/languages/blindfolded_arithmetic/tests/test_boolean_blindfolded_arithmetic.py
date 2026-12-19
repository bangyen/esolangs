"""Tests for the Blindfolded Arithmetic Boolean generator."""

from math import log2

import pytest

import esolangs
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from tests.proofs._locality import worst_commands
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_every_row,
    assert_interior_prefix_lookup,
    measure_run,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Blindfolded Arithmetic", table)


def test_the_input_is_the_row_number() -> None:
    """The input must be positive, so row 0 is fed as 1."""
    assert esolangs.describe("Blindfolded Arithmetic").input_shape == "row_number"
    assert esolangs.encode_inputs("Blindfolded Arithmetic", [0, 0]) == "1\n"
    assert esolangs.encode_inputs("Blindfolded Arithmetic", [1, 0]) == "3\n"
    assert_analysis_complement("Blindfolded Arithmetic", "read_at")
    _check_alternating_rounds()
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                source = esolangs.generate(
                    "Blindfolded Arithmetic", bit * (1 << n), **options
                ).source
                assert len(source.replace("\n", "")) == 11
                for row in (0, 1, (1 << n) - 1):
                    vm = make_vm("Blindfolded Arithmetic", source, stdin=f"{row + 1}\n")
                    steps, state = measure_run(vm)
                    assert vm.output == bit
                    assert steps == 2
                    assert state.bits <= n + 8


def test_the_radices_tell_rows_apart_and_race() -> None:
    """Both radices answer every row; the shorter ships, radix 32 on dense n=8."""
    from esolangs.languages.blindfolded_arithmetic import generator as boolean

    table = "".join(str(row * row % 37 % 2) for row in range(256))
    language = esolangs.Language("Blindfolded Arithmetic")
    sizes = {}
    for base in (boolean._OCTAL, boolean._RADIX_32):
        code = boolean._table_integer(table, base)
        sizes[base.width] = len(code)
        program = ";".join([*code, *boolean._lookup(8, list(range(8)))])
        for row in (0, 1, 127, 128, 254, 255):
            result = language.run(program, stdin=f"{row + 1}\n").unwrap()
            assert result.output == table[row]
    assert sizes[5] < sizes[3]


def _check_alternating_rounds() -> None:
    from esolangs.languages.blindfolded_arithmetic.interpreter import _Machine

    # Both counter parities, ignored positions and complemented/mirrored answers.
    for table in (
        "0110",
        "01101001",
        "01011010",
        "00000001",
        "11111110",
        "0110100110010110",
        "1001011001101001",
    ):
        program = esolangs.generate("Blindfolded Arithmetic", table).source
        for row, bit in enumerate(table):
            io = ScriptedIO(f"{row + 1} 99")
            machine = _Machine(program, io)
            for _ in range(program.count(";") + 1):
                machine.step()
            assert machine.halted
            assert machine.state[1] == len(machine.program) - 1
            assert io.getvalue() == bit
            assert io.reads == 1
            assert io.input_num() == 99


@pytest.mark.medium
@pytest.mark.parametrize("n", [4, 8])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: one of 864 instruction forms a command."""
    t = 1 << n
    assert worst_commands("Blindfolded Arithmetic", n) >= t / log2(864)


def test_interior_prefix_lookup() -> None:
    assert_interior_prefix_lookup("Blindfolded Arithmetic", 1007)
