"""Tests for the Hot Boolean generator."""

import pytest

import esolangs
from esolangs.generation.projection import readings
from esolangs.languages.hot.generator import _rotated
from esolangs.languages.hot.interpreter import run
from esolangs.runtime.io import ScriptedIO
from scripts.plain_audit import benchmark, random_tables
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


#: The not-a-clock tables: the 12 at n=6 and 8 and the 48 random ones at n=8, which
#: run every reader on every atom, and one at n=10.  Each of the 12 stores 342
#: atoms there; ``random`` is the one the route ships.
_CLOCK = [
    (f"{name}@{n}", table) for n in (6, 8) for name, table in benchmark(n).items()
]
_CLOCK += [(f"{name}@8", table) for name, table in random_tables(8).items()]
_CLOCK.append(("random@10", benchmark(10)["random"]))


@pytest.mark.slow
@pytest.mark.parametrize(("name", "table"), _CLOCK, ids=[name for name, _ in _CLOCK])
def test_rotated_rows_are_not_a_clock(name: str, table: str) -> None:
    """Every row of the rotated route, forced on each reading, ignores what follows.

    The route reads one bit past its input, the end marker, and ``A`` runs only
    after it.  So the inputs alone, or followed by a newline and junk, give the
    same answer and the same one read past the inputs: the end of the input, or
    the newline, after which the interpreter reads 0s and nothing more.  This
    also runs :data:`_ROW_READERS` and :data:`_ROT` on every row they serve.
    """
    n = len(table).bit_length() - 1
    for kept in readings(table, n):
        program = _rotated(table, kept)
        assert program is not None
        for row, answer in enumerate(table):
            inputs = esolangs.encode_inputs(
                "Hot", [row >> k & 1 for k in range(n)][::-1]
            )
            seen = set()
            for tail in ("", "\n", "\n111", "\n0\n0"):
                io = ScriptedIO(inputs + tail)
                run(program, io)
                assert io.position() == n + (tail != ""), (name, kept, row, tail)
                seen.add((io.getvalue(), io.reads + io.past_end))
            assert seen == {(answer, n + 1)}, (name, kept, row, seen)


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
