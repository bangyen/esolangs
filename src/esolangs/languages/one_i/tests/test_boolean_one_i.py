"""Tests for the 1 + i Boolean generator."""

import random

import pytest

import esolangs
from esolangs.languages.one_i import generator
from esolangs.languages.one_i import interpreter as native
from tests.support import generator_support as checks
from tests.support.event_io import ReadFirstIO
from tests.support.witness_tables import SMALL_TABLES as TABLES


def _answers(program: str, table: str) -> None:
    """Every row answers and reads its inputs and no more."""
    n = len(table).bit_length() - 1
    for row, answer in enumerate(table):
        stdin = esolangs.encode_inputs("1 + i", [int(bit) for bit in f"{row:0{n}b}"])
        io = ReadFirstIO(stdin + "7\n", expected=n)
        native.run(program + "p", io)
        assert io.getvalue() == answer, (program, row)
        assert io.input_num() == 7


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        checks.assert_every_row("1 + i", table)


def test_every_leaf_answers() -> None:
    """Every table of two inputs, alone and behind and before ignored ones."""
    for value in range(1, 15):
        table = f"{value:04b}"
        for n, live in ((2, [0, 1]), (4, [1, 3]), (5, [0, 2])):
            wide = "".join(
                table[2 * (row >> n - 1 - live[0] & 1) + (row >> n - 1 - live[1] & 1)]
                for row in range(1 << n)
            )
            _answers(generator._tree(table, live, n), wide)


@pytest.mark.parametrize(
    ("name", "chars"),
    # Bits of b weigh against those of a; an ignored input lies between them.
    [("less", 51), ("equal", 63), ("ones", 38), ("ignored", 40)],
)
def test_inputs_weigh_against_each_other(name: str, chars: int) -> None:
    n = 7 if name == "ignored" else 6
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "equal": lambda row: row >> 3 == row & 7,
        "ones": lambda row: (row >> 3).bit_count() > (row & 7).bit_count(),
        "ignored": lambda row: (row >> 4).bit_count() > (row & 7).bit_count(),
    }[name]
    table = "".join(str(int(answer(row))) for row in range(1 << n))
    assert len(generator.one_i(table)) == chars
    checks.assert_every_row("1 + i", table)


def test_every_walk_answers() -> None:
    """Few states walk any table, ignored inputs or not; random tables have many."""
    rng = random.Random(3)
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(64))
    for table in ("0110", "10010110", adjacent, f"{rng.getrandbits(16):016b}"):
        m = len(table).bit_length() - 1
        for n, used in ((m, [*range(m)]), (m + 2, [*range(1, m + 1)])):
            program = generator._walked(table, used, n)
            assert program is not None
            wide = "".join(bit * (1 << n - 1 - used[-1]) for bit in table)
            _answers(program, wide * (1 << used[0]))
    many = "".join(rng.choice("01") for _ in range(1 << 11))
    assert generator._walked(many, [*range(11)], 11) is None


def test_steps_reach_every_target() -> None:
    """Rises and falls of any size, from a value of either sign, and none."""
    for child, low in (([0, 1, 1, 0], -2), ([3, 0, 5, 5, 1], 0), ([2, 2], 0)):
        for at, value in enumerate(child, low):
            code = generator._number(at) + generator._step(child, low) + "p"
            assert esolangs.run("1 + i", code).unwrap().output == str(value)


def test_numbers_of_either_sign() -> None:
    """-1 is ``ii*``, a character under 1, and each doubling keeps its sign."""
    for k in range(-40, 41):
        code = generator._number(k) + "p"
        assert esolangs.run("1 + i", code).unwrap().output == str(k)
    assert len(generator._number(-1)) + 1 == len(generator._number(1))


def test_constants_read_every_input() -> None:
    for n, bit, _options, program in checks.constant_programs("1 + i", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(
                esolangs.encode_inputs("1 + i", [int(b) for b in row]) + "7\n",
                expected=n,
            )
            checks.assert_constant_output(native.run, program, io, bit, n)
            assert io.input_num() == 7
