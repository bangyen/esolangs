"""Execution tests for the EGL boolean generator."""

import itertools
import random
from unittest.mock import patch

import pytest

from esolangs.languages.egl import generator as tools
from esolangs.languages.egl.generator import _balance
from esolangs.languages.egl.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_an_ignored_input_costs,
    assert_constant_output,
    constant_programs,
)


def execute(program: str, bits: tuple[int, ...]) -> tuple[str, int]:
    io = ScriptedIO("".join(f"{bit}" for bit in bits))
    run(program, io)
    return io.getvalue(), io.position()


@pytest.mark.medium
def test_the_walk_is_branch_free() -> None:
    """One guard and one counter loop an input, no other: the table is not a tree."""
    assert_analysis_complement("EGL", "input_weights")
    program = tools._looked_up(tools.input_weights("01101001", 3))
    assert program.count("(") == 6
    assert program.count("(->") == 3


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_into_scratch_and_prints_a_literal(n: int, bit: str) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    default = tools.egl(table)
    programs = [tools.egl(table, width) for width in (None, 1, 20)]
    for program in programs:
        assert program.startswith("2,1:")
        assert program.count("x") == n
        assert "(" not in program
    for program in [*programs, _balance(default)]:
        for bits in itertools.product((0, 1), repeat=n):
            assert execute(program, bits) == (bit, n)


def test_size_is_table_content_only() -> None:
    """Two asymmetric tables of one arity and one popcount render alike in length.

    Both read every input: an ignored one is a bare ``x`` and drops the table
    to the rest's.  A table that a weighted sum of the inputs decides takes
    fewer cells.
    """
    with patch.object(tools, "_summed", return_value=None):
        assert len(tools.egl("01011001")) == len(tools.egl("00101101"))


def test_wrapped_programs_still_compute_the_table() -> None:
    table = "10010110"
    for width in (5, 20, 80):
        program = tools.egl(table, width)
        assert max(map(len, program.split("\n"))) <= max(width, len("8,2:"))
        for bits in itertools.product((0, 1), repeat=3):
            index = int("".join(map(str, bits)), 2)
            assert execute(program, bits) == (table[index], 3)


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped() -> None:
    """A bare ``x``, in the lookup: the walk would take the one-hot table."""
    with patch.object(tools, "_walked", return_value=None):
        assert_an_ignored_input_costs("EGL", 6, 1)


def _check_constants() -> None:
    for n, bit, _options, program in constant_programs("EGL", range(1, 13)):
        for row in ("0" * n, "1" * n):
            io = ReadFirstIO(row + "7", expected=n)
            assert_constant_output(run, program, io, bit, n)
            assert io.input_char() == ord("7")


@pytest.mark.medium
def test_paired_cells_decode_with_idle_inputs() -> None:
    """Every pair in a cell, picked by the last input that counts."""
    rng = random.Random(1847)
    live = "".join(rng.choice("01") for _ in range(32))
    idle = "".join(live[row >> 1] for row in range(64))
    for table in ("0" * 32 + live, live + "1" * 32, idle, live[::-1] + live):
        program = tools._paired(tools.input_weights(table, 6))
        assert program is not None
        rows = itertools.product((0, 1), repeat=6)
        assert [execute(program, bits) for bits in rows] == [(bit, 6) for bit in table]


def test_a_pair_of_rows_needs_two_columns() -> None:
    """With one live input the way home left the grid."""
    assert tools._paired(tools.input_weights("0011", 2)) is None


def test_two_adjacent_ones_are_one_loop() -> None:
    table = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    program = tools.egl(table)
    assert program == tools._walked(table, 12)
    assert len(program) == 115
