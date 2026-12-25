"""Tests for the Hot Boolean generator."""

import pytest

from esolangs.languages.hot.generator import lookup
from esolangs.languages.hot.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import (
    assert_every_row,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Hot", table)
    _check_selectors()


class _Counted(ScriptedIO):
    """Input that fails the test when it is read past its end."""

    def input_char(self, prompt: str = "Input: ") -> int:
        try:
            return super().input_char(prompt)
        except EOFError:
            pytest.fail("read past the input")


@pytest.mark.medium
def test_eight_rows_in_three_entries() -> None:
    """Every block of eight rows, and inputs ignored before and among the last three."""
    tables = [f"{block:08b}" for block in range(256)]
    tables += ["01101001" * 2, "0011010111001010" * 4, "0110" * 4 + "1101" * 4]
    for table in tables:
        program = lookup(table, list(range(len(table).bit_length() - 1)), 8)
        if program is None:
            continue
        n = len(table).bit_length() - 1
        for row, answer in enumerate(table):
            io = _Counted(f"{row:0{n}b}")
            run(program, io)
            assert io.getvalue() == answer, (table, row)


def _check_selectors() -> None:
    """Each selector keeps a_j and passes a later argument on to it."""
    from esolangs.languages.hot.generator import _select
    from esolangs.languages.hot.interpreter import _advance, _prepare_source

    marks = ["K"]
    for _ in range(9):
        marks.append(f"(K{marks[-1]})")
    for width in range(1, 10):
        for j in range(width):
            items = "".join(f"(C{mark})" for mark in marks[:width])
            state = _prepare_source(f"({_select(width, j)}){items}(DK)")
            while state[0] != "C":
                state = _advance(state, None)[0]
            assert state == _prepare_source(f"C{marks[j]}(DK)"), (width, j)
