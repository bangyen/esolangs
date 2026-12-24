"""Tests for the Blindfolded Arithmetic Boolean generator."""

from functools import cache, partial
from math import log2

import pytest

import esolangs
from esolangs.languages.blindfolded_arithmetic.generator import _MIXED, _windows
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from tests.proofs._locality import worst_commands
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_every_row,
    assert_interior_prefix_lookup,
    assert_three_parts,
    assert_two_halves,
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


def test_both_bases_tell_rows_apart_and_race() -> None:
    """Both bases answer every row; the shorter ships, the mixed one on dense n=8."""
    from esolangs.languages.blindfolded_arithmetic import generator as boolean

    dense = "".join(str(row * row % 37 % 2) for row in range(256))
    # Runs of both bits, entered mid-window, reach the power shift.
    broken = dense[:21] + "1" * 90 + dense[111:130] + "0" * 101 + dense[231:]
    language = esolangs.Language("Blindfolded Arithmetic")
    for table in (dense, broken):
        sizes = []
        for base in ("octal", "mixed"):
            code = boolean._table_integer(table, base)
            sizes.append(len(code))
            lookup, counter = boolean._lookup(8, list(range(8)))
            program = ";".join(
                boolean._finish(code + lookup, counter, flip=False, held=False)
            )
            for row in (0, 1, 20, 21, 110, 127, 128, 130, 231, 254, 255):
                result = language.run(program, stdin=f"{row + 1}\n").unwrap()
                assert result.output == table[row]
        assert sizes[1] < sizes[0]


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
    assert_interior_prefix_lookup("Blindfolded Arithmetic", 953)


def test_the_table_takes_at_most_3_instructions_for_4_rows() -> None:
    """Windows kept inside six-row blocks bound the parse, which may cross them.

    A block maps the costs of its carries out to those of its carries in, so
    the dearest table is a longest path over the costs' gaps.  Its share falls
    with n, 49 of 64 rows at n=6 and 742 of 1,024 at n=10.
    """
    sums, shifts, moves = _windows("mixed")
    carries = range(-_MIXED.carry, _MIXED.carry + 1)
    block = max(shifts)
    far = 99

    def gaps(costs: list[int]) -> tuple[int, tuple[int, ...]]:
        least = min(costs)
        return least, tuple(cost - least for cost in costs)

    @cache
    def below(above: tuple[int, ...], digit: int) -> tuple[int, tuple[int, ...]]:
        costs = {block: list(above)}
        for at in range(block - 1, -1, -1):
            costs[at] = [
                min(
                    costs[at + width][out + _MIXED.carry] + price
                    for width in shifts
                    if at + width <= block
                    for out, price in moves[width][
                        (digit >> at & ((1 << width) - 1)) + carry
                    ]
                )
                for carry in carries
            ]
        return gaps(costs[0])

    for n in range(6, 11):
        blocks, top = divmod((1 << n) - 1, block)
        front: dict[tuple[int, ...], int] = {}
        for digit in range(2 << top):
            least, state = gaps([len(sums.get(digit + c, "?" * far)) for c in carries])
            front[state] = max(front.get(state, 0), least)
        for _ in range(blocks):
            after: dict[tuple[int, ...], int] = {}
            for state, common in front.items():
                for digit in range(1 << block):
                    least, following = below(state, digit)
                    after[following] = max(after.get(following, 0), common + least)
            front = after
        worst = max(common + state[_MIXED.carry] for state, common in front.items())
        assert worst <= 3 * (1 << n) // 4 + 1


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 9,941 chars as one lookup."""
    assert_two_halves("Blindfolded Arithmetic", 1_325)
    # Three tables of four inputs xored: 1,163 chars as two lookups.
    assert_three_parts("Blindfolded Arithmetic", 971)
    _check_walks()


def _check_walks() -> None:
    """The program runs twice to reach the start, then once an input."""
    from esolangs.languages.blindfolded_arithmetic import generator as boolean
    from esolangs.languages.blindfolded_arithmetic.interpreter import _Machine
    from esolangs.languages.blindfolded_arithmetic.walk import walked

    bases = {
        boolean._POWERS[name]: partial(boolean._table_integer, name=name)
        for name in boolean._NAMES
    }
    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (293, 299)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (467, 473)),
        # No state goes to the start on a 0: a code of its own leads the first run in.
        (lambda row: row & 15 == 6, None),
    ):
        for n, size in zip((8, 12), sizes or (), strict=False):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(boolean.blindfolded_arithmetic(table)) == size
        for n in (2, 4, 6):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            if len(set(table)) < 2:
                continue
            code = walked(table, n, bases)
            assert code is not None
            for row in range(1 << n):
                io = ScriptedIO(f"{row + 1} 99")
                machine = _Machine(code, io)
                steps, state = measure_run(machine)
                assert io.getvalue() == table[row]
                assert io.reads == 1
                assert steps == (n + 2) * (code.count(";") + 1) - 1
                assert state.bits <= 512
