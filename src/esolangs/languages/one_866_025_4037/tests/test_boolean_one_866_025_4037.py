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
    _check_shared_terms()
    from esolangs.languages.one_866_025_4037 import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("1-866-025-4037", "00001111")


def test_list_and_skip_rewrites() -> None:
    from esolangs.languages.one_866_025_4037.generator import one_866_025_4037
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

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
                    assert steps == 2 * n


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


def _check_shared_terms() -> None:
    """K and W equal the measured worst; the route wins on a narrow table.

    Equality is the positive control: a term one off fails.
    """
    from esolangs.languages.one_866_025_4037 import generator
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.languages.one_866_025_4037.proof_formulas import (
        execution_terms,
        workspace_terms,
    )
    from tests.support.generator_support import measured_worst
    from tests.support.witness_tables import mod3_narrow, narrow_automaton

    for table, rows in (
        (mod3_narrow(7), None),
        (narrow_automaton(8, 4, 1), None),
        (mod3_narrow(16), (0, 21_845, 43_690, 65_535)),
    ):
        n = len(table).bit_length() - 1
        source = generator.one_866_025_4037(table)
        assert source == generator._shared(table, 1 << 30)
        k = execution_terms(n, source)["K"]
        w = workspace_terms(n, source)["W"]
        steps, bits = measured_worst(_Machine, "1-866-025-4037", source, table, rows)
        if rows is None:
            assert (steps, bits) == (k, w)
        else:
            assert (len(source), k, w) == (877, 104, 3522)
            assert len(generator._unshared(table, n)) == 262_141
            assert steps <= k <= 16 * n
            assert bits <= w
    tree = generator._unshared("0110", 2)
    assert execution_terms(2, tree) == {"K": 0}
    assert workspace_terms(2, tree) == {"W": 0}
