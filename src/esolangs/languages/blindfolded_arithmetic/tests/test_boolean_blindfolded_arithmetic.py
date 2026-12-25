"""Tests for the Blindfolded Arithmetic Boolean generator."""

import re
from math import log2

import pytest

import esolangs
from esolangs.languages.blindfolded_arithmetic.generator import (
    _numbers,
    blindfolded_arithmetic,
)
from esolangs.languages.blindfolded_arithmetic.interpreter import _Machine
from esolangs.languages.blindfolded_arithmetic.walk import walked
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from tests.proofs._locality import worst_commands
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_every_row,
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
    assert_analysis_complement("Blindfolded Arithmetic", "input_weights")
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


def test_windowed_digits_build_the_number() -> None:
    """Both codes leave the number, with the registers they name; digits win at n=8."""
    dense = "".join(str(row * row % 37 % 2) for row in range(256))
    broken = dense[:21] + "1" * 90 + dense[111:130] + "0" * 101 + dense[231:]
    # A carry out of the last window, and one row.
    for table in (dense, broken, "1" * 9, "1", "0110"):
        sizes = []
        for code, held in _numbers(table):
            sizes.append(len(code))
            env = dict.fromkeys("abcde", 0) | {"i": 7}
            for line in code:
                left, op, right = re.fullmatch(r"\w=(\w)(.)(\w)", line).groups()
                x, y = env[left], env[right]
                env[line[0]] = {"+": x + y, "-": x - y, "*": x * y, "/": x // (y or 1)}[
                    op
                ]
            assert env["b"] == int(table[::-1], 2)
            assert all(env[name] == 1 << log for log, name in held.items())
        assert len(sizes) == 2
        assert len(table) < 256 or sizes[1] < 0.7 * sizes[0]


def _check_alternating_rounds() -> None:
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


def test_walks_rerun_once_an_input() -> None:
    """The program runs twice to reach the start, then once an input."""
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (299, 305)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (473, 479)),
        # No state goes to the start on a 0: a code of its own leads the first run in.
        (lambda row: row & 15 == 6, None),
    ):
        for n, size in zip((8, 12), sizes or (), strict=False):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(blindfolded_arithmetic(table)) == size
        for n in (2, 4, 6):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            if len(set(table)) < 2:
                continue
            code = walked(table, n, _numbers)
            assert code is not None
            for row in range(1 << n):
                io = ScriptedIO(f"{row + 1} 99")
                machine = _Machine(code, io)
                steps, state = measure_run(machine)
                assert io.getvalue() == table[row]
                assert io.reads == 1
                assert steps == (n + 2) * (code.count(";") + 1) - 1
                assert state.bits <= 512
