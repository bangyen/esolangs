"""Tests for the Hot Boolean generator."""

import pytest

import esolangs
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_halves_in_step,
    assert_three_parts,
    assert_two_halves,
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer(monkeypatch) -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Hot", table)
    _check_selectors()
    _check_shared_terms()
    from esolangs.languages.hot import generator

    canonical = generator.subtree_ids

    def wrong_children(table):
        ids = [list(row) for row in canonical(table)]
        ids[1][1] = ids[1][0]
        return ids

    with monkeypatch.context() as patch:
        patch.setattr(generator, "subtree_ids", wrong_children)
        with pytest.raises(AssertionError):
            assert_every_row("Hot", "0011")


def test_the_bits_are_one_unseparated_string(monkeypatch) -> None:
    assert esolangs.encode_inputs("Hot", [1, 0]) == "10"

    from esolangs.languages.hot import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Hot",
        esolangs.generate("Hot", "01").source,
        interpreter,
        "_prepare_source",
        monkeypatch,
        cases=(("1", "1"), ("0", "0"), ("1", "1")),
    )


def test_an_ignored_input_folds_its_subtree() -> None:
    """Ignored inputs read once and keep a single copy of their subtree."""
    folded = len(esolangs.generate("Hot", "0110" * 4).source)
    assert folded < len(esolangs.generate("Hot", "0110100110010110").source)


@pytest.mark.parametrize("n", [1, 3, 4, 6, 7, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.hot.interpreter import _Machine

    rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("Hot", bit * (1 << n), **options).source
            if not options:
                assert len(program) == 4 * n + 3
            for row in rows:
                io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                machine = _Machine(program, io)
                steps = 0
                while not machine.halted and steps <= 4 * n + 3:
                    machine.step()
                    steps += 1
                assert machine.halted
                assert steps == 4 * n + 3
                assert machine.pending is None
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_char() == ord("Q")


def test_three_input_corpus_size() -> None:
    _check_majority_sizes()
    assert three_input_corpus_size("Hot") == 12348


def _check_majority_sizes() -> None:
    from esolangs.languages.hot.interpreter import _Machine

    for n, size in ((2, 27), (3, 42), (7, 82), (8, 80)):
        table = "".join(str(int(2 * row.bit_count() > n)) for row in range(1 << n))
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("Hot", table, **options).source
            if not options:
                assert len(program) == size
            for row in (0, (1 << n) // 3, (1 << n) - 1):
                io = ScriptedIO(f"{row:0{n}b}" + "Q")
                machine = _Machine(program, io)
                while not machine.halted:
                    machine.step()
                assert io.getvalue() == table[row]
                assert io.reads == n
                assert io.past_end == 0
                assert machine.pending is None
                assert io.input_char() == ord("Q")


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


def _check_shared_terms() -> None:
    """K and W equal the measured worst; the route wins on a narrow table.

    Equality is the positive control: a term one off fails.
    """
    from esolangs.languages.hot import generator
    from esolangs.languages.hot.interpreter import _Machine
    from tests.support.generator_support import measured_worst
    from tests.support.witness_tables import mod3_narrow, narrow_automaton

    for table, rows in (
        (mod3_narrow(5), None),
        (narrow_automaton(7, 4, 1), None),
        (mod3_narrow(16), (0, 21_845, 43_690, 65_535)),
    ):
        source = generator._shared(table, 1 << 30)
        measured_worst(_Machine, "Hot", source, table, rows)
        if rows is not None:
            assert len(generator._tree(table)) == 589_815


@pytest.mark.medium
def test_the_lookup_reads_every_entry_code() -> None:
    """Each code under each reader, with ignored inputs in every position."""
    from esolangs.languages.hot.generator import _listed
    from tests.support.evaluation import _evaluate

    table = "0001101111001001"
    assert _evaluate("Hot", _listed(table, [0, 1, 2, 3], 4), inputs=4) == table
    for kept in ([0], [2], [0, 2], [1, 3], [0, 1], [2, 3], [0, 3]):
        small = table[: 1 << len(kept)] if len(kept) > 1 else "10"
        wide = "".join(
            small[int("".join(f"{row:04b}"[i] for i in kept), 2)] for row in range(16)
        )
        program = _listed(wide, kept, 4)
        assert _evaluate("Hot", program, inputs=4) == wide, kept


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 2,278 chars as one lookup."""
    assert_two_halves("Hot", 510)
    # Three tables of five inputs xored: 1,506 chars as two lookups.
    assert_three_parts("Hot", 753, 5)
    _check_walks()
    _check_numerals()


def _check_walks() -> None:
    """One step is repeated; ignored inputs outside the walk are read plainly."""
    from esolangs.languages.hot.generator import _LEAVES, _select, hot
    from esolangs.languages.hot.interpreter import _Machine
    from esolangs.languages.hot.walk import walked

    for rule, sizes in (
        (lambda row: row & row >> 1 > 0, (130, 141)),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, (294, 398)),
    ):
        for n, size in zip((8, 12), sizes, strict=True):
            table = "".join(str(int(rule(row))) for row in range(1 << n))
            assert len(hot(table)) == size
        small = "".join(str(int(rule(row))) for row in range(16))
        for kept in ([0, 1, 2, 3], [1, 2, 3, 4], [0, 2, 3, 5], [2, 3, 5, 6]):
            code = walked(small, kept, 7, _select, _LEAVES)
            assert code is not None
            for row in range(1 << 7):
                bits = f"{row:07b}"
                io = ReadFirstIO(bits, expected=7)
                machine = _Machine(code, io)
                while not machine.halted:
                    machine.step()
                assert io.getvalue() == small[int("".join(bits[i] for i in kept), 2)]


def _check_numerals() -> None:
    """``numeral(k) C x`` outputs k zeros before x runs."""
    from math import log2

    from esolangs.languages.hot.interpreter import _advance, _prepare_source
    from esolangs.languages.hot.walk import numeral

    for count in range(1, 41):
        assert len(numeral(count)) <= 32 * log2(count) + 2
        state, zeros = _prepare_source(f"{numeral(count)}C(DK)"), 0
        while state[0] != "D":
            state, out = _advance(state, None)
            zeros += out == 0
        assert zeros == count


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Hot", 232)
