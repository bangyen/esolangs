"""Tests for the 1-866-025-4037 Boolean generator."""

import pytest

from esolangs.languages.one_866_025_4037.walk import walk_halves
from tests.support.generator_support import (
    assert_every_row,
    assert_three_parts,
    assert_two_halves,
    assert_two_numbers,
)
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


@pytest.mark.medium
def test_each_code_reads_its_inputs_then_prints_its_row() -> None:
    """Every leaf of both widths, alone with its arguments."""
    from esolangs.languages.one_866_025_4037.generator import _CODES
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    for held, (arguments, codes) in _CODES.items():
        assert len(codes) == 1 << (1 << held)
        for answers, leaf in codes.items():
            for row, answer in enumerate(answers):
                io = ScriptedIO(f"{row:0{held}b}" if held else "")
                machine = _Machine("`" * len(arguments) + leaf + "".join(arguments), io)
                while not machine.halted:
                    before = io.getvalue(), io.progress()
                    machine.step()
                    if io.getvalue() and not before[0]:
                        assert before[1] == held
                assert io.getvalue() == answer, (leaf, row)


def test_list_and_skip_rewrites(monkeypatch) -> None:
    from esolangs.languages.one_866_025_4037 import generator
    from esolangs.languages.one_866_025_4037.generator import one_866_025_4037
    from esolangs.languages.one_866_025_4037.interpreter import _Machine
    from esolangs.runtime.io import ScriptedIO

    # The walk undercuts the list from n = 12; the list's text is what is pinned.
    monkeypatch.setattr(generator, "walked", lambda *_: None)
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
                    # One drain of n - 1 reads: o, the skip's read and K' a read.
                    assert len(program) == 2 * n + 17
                    assert steps == 3 * n + 2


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
    from tests.support.generator_support import measured_worst
    from tests.support.witness_tables import mod3_narrow, narrow_automaton

    for table, rows in (
        (mod3_narrow(7), None),
        (narrow_automaton(8, 4, 1), None),
        (mod3_narrow(16), (0, 21_845, 43_690, 65_535)),
    ):
        n = len(table).bit_length() - 1
        source = generator._shared(table, 1 << 30)
        measured_worst(_Machine, "1-866-025-4037", source, table, rows)
        if rows is not None:
            assert len(source) == 877
            assert len(generator.one_866_025_4037(table)) <= 877
            tree = generator._tree(table, generator.subtree_ids(table), n - 2, 2)
            assert len(tree) == 98_337
    # Coded leaves on their own, walked alike.
    for held, n in ((1, 4), (2, 6)):
        table = f"{0x9E3779B97F4A7C15 >> 64 - (1 << n):0{1 << n}b}"
        source = generator._tree(table, generator.subtree_ids(table), n - held, held)


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 3,577 chars as one lookup."""
    assert_two_halves("1-866-025-4037", 377)
    # Three tables of four inputs xored: 363 chars as two lookups.
    assert_three_parts("1-866-025-4037", 203)


def test_two_numbers_are_walked_in_step() -> None:
    """Forced walks answer every row; two numbers sharing a 1 pin the size."""
    assert_two_numbers("1-866-025-4037", 93, walk_halves)
