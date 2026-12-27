"""Tests for the 1-866-025-4037 Boolean generator."""

import pytest

from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert_every_row("1-866-025-4037", table)
    _check_selectors()
    _check_narrow_tables()
    from esolangs.languages.one_866_025_4037 import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("1-866-025-4037", "11010011")


@pytest.mark.medium
def test_each_leaf_reads_its_input_then_prints_its_row() -> None:
    """Every two-row leaf, alone with its arguments."""
    from esolangs.languages.one_866_025_4037.generator import _ARGUMENTS, _LEAVES
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    assert len(_LEAVES) == 4
    for answers, leaf in _LEAVES.items():
        for row, answer in enumerate(answers):
            io = ScriptedIO(str(row))
            machine = _Machine("`" * len(_ARGUMENTS) + leaf + "".join(_ARGUMENTS), io)
            while not machine.halted:
                before = io.getvalue(), io.progress()
                machine.step()
                if io.getvalue() and not before[0]:
                    assert before[1] == 1
            assert io.getvalue() == answer, (leaf, row)


def _check_selectors() -> None:
    """Each selector keeps a_j and passes a later argument on to it."""
    from esolangs.languages.one_866_025_4037.generator import _select
    from esolangs.languages.one_866_025_4037.interpreter import (
        _advance,
        _prepare_source,
    )

    marks = ["k"]
    for _ in range(9):
        marks.append(f"`k{marks[-1]}")
    for width in range(1, 10):
        for j in range(width):
            term = _select(width, j)
            for mark in marks[:width]:
                term = f"`{term}`1{mark}"
            state = _prepare_source(f"`{term}`0k")
            while state[0] != "1":
                state = _advance(state, None)[0]
            assert state == _prepare_source(f"``1{marks[j]}`0k"), (width, j)


def _check_narrow_tables() -> None:
    """A walk answers a table of few states, and its states' count is the size."""
    from esolangs.languages.one_866_025_4037.generator import one_866_025_4037
    from tests.support.witness_tables import mod3_narrow

    for n, size in ((8, 135), (12, 143)):
        assert len(one_866_025_4037(mod3_narrow(n))) == size
        assert_every_row("1-866-025-4037", mod3_narrow(n))


def test_an_ignored_input_moves_the_list_by_where_it_sits() -> None:
    """At n=6, T/2+2n+101 = 145 plus 14 last, 8 first or next-to-last, 66 between.

    The middle case passes T+2n+101 = 177, so the list of every input ships.
    """
    import random

    from esolangs.languages.one_866_025_4037.generator import (
        _listed,
        one_866_025_4037,
    )

    n = 6
    answers = [random.Random(0).getrandbits(1) for _ in range(1 << n)]
    for ignored, size in ((None, 177), (0, 153), (2, 211), (4, 153), (5, 159)):
        kept = [i for i in range(n) if i != ignored]
        table = "".join(
            str(
                answers[
                    sum(
                        (row >> n - 1 - i & 1) << len(kept) - 1 - k
                        for k, i in enumerate(kept)
                    )
                ]
            )
            for row in range(1 << n)
        )
        assert len(_listed(table, kept)) == size, ignored
        assert len(one_866_025_4037(table)) <= 177
