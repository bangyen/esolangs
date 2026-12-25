"""Tests for the 1-866-025-4037 Boolean generator."""

import random
from itertools import pairwise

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
def test_each_code_reads_its_inputs_then_prints_its_row() -> None:
    """Every four-row leaf, alone with its arguments."""
    from esolangs.languages.one_866_025_4037.generator import _ARGUMENTS, _LEAVES
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    assert len(_LEAVES) == 16
    for answers, leaf in _LEAVES.items():
        for row, answer in enumerate(answers):
            io = ScriptedIO(f"{row:02b}")
            machine = _Machine("`" * len(_ARGUMENTS) + leaf + "".join(_ARGUMENTS), io)
            while not machine.halted:
                before = io.getvalue(), io.progress()
                machine.step()
                if io.getvalue() and not before[0]:
                    assert before[1] == 2
            assert io.getvalue() == answer, (leaf, row)


def test_list_and_skip_rewrites(monkeypatch) -> None:
    from esolangs.languages.one_866_025_4037 import generator
    from esolangs.languages.one_866_025_4037.generator import one_866_025_4037
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    # The walk undercuts the list from n = 12; the list's text is what is pinned.
    monkeypatch.setattr(generator, "_walked", lambda *_: "")
    for n in (5, 8, 12):
        profile = "001" * (n + 1)
        table = "".join(profile[row.bit_count()] for row in range(1 << n))
        last = len(table) - 1
        rows = range(len(table)) if n <= 8 else (0, last // 3, last)
        for truth_table in (table, "0" * len(table)):
            program = one_866_025_4037(truth_table)
            listed = truth_table == table
            if listed:
                assert len(program) == 8 * n + 31
            for row in rows:
                stream = ScriptedIO(f"{row:0{n}b}")
                machine = _Machine(program, stream)
                steps = 0
                while not machine.halted:
                    machine.step()
                    steps += 1
                assert stream.progress() == n
                assert stream.getvalue() == truth_table[row]
                if listed:
                    assert steps == 3 * n + 4 * row.bit_count() + 7 - 2 * (row == last)
                else:
                    # One skip applied n times.
                    assert len(program) == 2 * n + 15
                    assert steps == 3 * n + 4


def test_ignored_last_inputs_leave_the_tree() -> None:
    """The prints read them, so each costs 16 characters, not half a tree."""
    from esolangs.languages.one_866_025_4037.generator import one_866_025_4037

    rng = random.Random(20261224)
    kept = f"{rng.getrandbits(64):064b}"
    sizes = []
    for late in range(4):
        table = "".join(bit * (1 << late) for bit in kept)
        sizes.append(len(one_866_025_4037(table)))
        assert_every_row("1-866-025-4037", table)
    assert [b - a for a, b in pairwise(sizes)] == [16, 16, 16]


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

    for n, size in ((8, 117), (12, 125)):
        assert len(one_866_025_4037(mod3_narrow(n))) == size
        assert_every_row("1-866-025-4037", mod3_narrow(n))
