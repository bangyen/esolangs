"""Tests for the 1-866-025-4037 Boolean generator."""

import pytest

from tests.support.generator_support import assert_every_row
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000", "0101" * 4):
        assert_every_row("1-866-025-4037", table)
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
