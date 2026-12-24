"""false generator tests."""

import random
import re

import pytest

import esolangs
from esolangs.languages.false import generator as boolean
from esolangs.languages.false.generator import false
from esolangs.languages.false.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_constant_roots,
)
from tests.support.witness_tables import row_bits


def test_false_three_input_total() -> None:
    """Every input that matters is read by position; all 256 tables' size."""

    assert_analysis_complement("FALSE", "read_at")
    assert sum(len(false(f"{value:08b}")) for value in range(256)) == 6078


def test_folding_shortens_a_constant_table() -> None:
    """A table whose rows agree collapses below one that folds nothing."""
    assert_constant_roots("FALSE", run)
    assert len(false("00000000")) < len(false("01101001"))


def test_few_states_are_walked_to_the_end_of_input() -> None:
    """The loop's one size fits any number of inputs, and it reads each once."""
    from esolangs.generation.machine import machine

    for word, size in (("11", 32), ("101", 40)):
        for n in (4, 7):
            rows = [f"{row:0{n}b}" for row in range(1 << n)]
            table = "".join(str(int(word in row)) for row in rows)
            found = machine(table)
            assert found is not None
            program = boolean._walk(found)
            assert len(program) == size
            for row, answer in zip(rows, table, strict=True):
                io = ScriptedIO(row)
                run(program, io)
                assert io.getvalue() == answer
                assert io.reads == n
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(false(adjacent)) == 32


def _holding(rows: set[int], n: int) -> str:
    return "".join("01"[row in rows] for row in range(1 << n))


def test_a_pushed_list_keeps_its_numbers_apart() -> None:
    """A quoted apostrophe is no opening quote, nor a quoted digit a number."""
    for entries in ([19, 1, 39, 1], [7, 49, 7, 48], [126, 127, 33, 32], [1, 1, 10]):
        io = ScriptedIO("")
        run(boolean._pushes(entries) + ".10," * len(entries), io)
        assert [int(line) for line in io.getvalue().split()] == entries


@pytest.mark.medium
def test_few_ones_are_listed() -> None:
    """Sixteen random ones at n=10."""
    table = _holding(set(random.Random(1).sample(range(1 << 10), 16)), 10)
    artifact = esolangs.generate("FALSE", table)
    assert len(artifact.source) == 93
    for row in range(0, 1 << 10, 7):
        assert artifact.evaluate(row_bits(row, 10)).answer == table[row]


def _listing(table: str, n: int) -> str:
    program = boolean._listed(table, boolean._index(n, list(range(n))))
    assert program is not None
    return program


def test_a_listed_product_never_wraps_to_zero() -> None:
    """The index of row 48 of twelve inputs is 3 * 2**16, and so is its gap."""
    table = _holding({48, 1072}, 12)
    for row in (0, 47, 48, 49, 1072, 4095):
        io = ScriptedIO(f"{row:012b}")
        run(_listing(table, 12), io)
        assert io.getvalue() == table[row], row


@pytest.mark.medium
def test_lists_reach_the_first_and_the_last_row() -> None:
    """The index stops at 0, which is also where row 0 starts."""
    for n in (1, 2, 5, 8):
        last = (1 << n) - 1
        for ones in ({0}, {last}, {0, last}, {0, 1}, set(range(last))):
            table = _holding(ones, n)
            for row in {0, 1, last - 1, last}:
                io = ScriptedIO(f"{row:0{n}b}")
                run(_listing(table, n), io)
                assert io.getvalue() == table[row], (table, row)


def test_narrow_programs_still_answer() -> None:
    """No line passes the width but one number, which stays whole."""
    for table in ("0110", "00010111", _holding({3, 77, 200}, 8)):
        n = len(table).bit_length() - 1
        for width in range(1, 9):
            program = false(table, width)
            longest = max(map(len, re.findall(r"[0-9]+|\S", program)))
            assert max(map(len, program.splitlines())) <= max(width, longest)
            for row in {0, 1, 2, 3, len(table) - 1}:
                io = ScriptedIO(f"{row:0{n}b}")
                run(program, io)
                assert io.getvalue() == table[row], (table, width, row)
