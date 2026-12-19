"""Tests for the Blindfolded Arithmetic Boolean generator."""

from math import log2

import pytest

import esolangs
from esolangs.languages.blindfolded_arithmetic.generator import _RADIX_32, _terms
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


@pytest.mark.medium
def test_six_inputs_take_at_most_105_instructions() -> None:
    """The shorter of a table and its complement needs 33 radix-32 additions.

    One pass over the 13 digits keeps, for each gap vector between both
    tables' carry costs, the dearest common part: both final costs grow with
    it alone.  Setup, shifts and lookup take 72, so 629 characters.
    """
    cost = {value: len(terms) for value, terms in _terms(_RADIX_32.width).items()}
    unreached = 99

    def advance(carries: tuple[int, int], digit: int) -> tuple[int, int]:
        low, high = carries
        return (
            min(low + cost[digit], high + cost[digit + 1]),
            min(low + cost[digit - 32], high + cost[digit - 31]),
        )

    front = {((0, unreached), (0, unreached)): 0}
    for place in range(13):
        digits = 16 if place == 12 else 32
        after: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
        for (table, complement), common in front.items():
            for digit in range(digits):
                left = advance(table, digit)
                right = advance(complement, digits - 1 - digit)
                least = min(*left, *right)
                gaps = (
                    (left[0] - least, left[1] - least),
                    (right[0] - least, right[1] - least),
                )
                after[gaps] = max(after.get(gaps, -1), common + least)
        front = after
    most = max(
        common
        + min(
            left[0],
            left[1] + cost[1],
            # The complement's answer is negated by one more instruction.
            right[0] + 1,
            right[1] + cost[1] + 1,
        )
        for (left, right), common in front.items()
    )
    assert most == 33
    from .resource_witnesses import resource_tables

    sizes = [
        len(esolangs.generate("Blindfolded Arithmetic", table).source)
        for table in resource_tables(6)
    ]
    assert max(sizes) == 6 * (most + 72) - 1 == 629
