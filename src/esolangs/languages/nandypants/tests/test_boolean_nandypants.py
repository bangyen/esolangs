"""Tests for the Nandypants Boolean generator."""

from random import Random

import pytest

import esolangs
from esolangs.languages.nandypants._banks import bank_lookup, bank_shape
from esolangs.languages.nandypants.interpreter import _Machine, _parse
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import assert_every_row, three_input_corpus_size
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import dense


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Nandypants", table)
    assert three_input_corpus_size("Nandypants") == 18275


def _assert_rows(source: str, n: int, table: str, rows: range) -> int:
    """Check each row's answer and that the next byte stays; return the peak."""
    image = (source, _parse(source))
    peak = 0
    for row in rows:
        io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
        machine = _Machine(image, io)
        peak = max(peak, count_steps(machine, 99_999))
        assert io.getvalue() == table[row], row
        assert io.past_end == 0
        assert machine.state.remaining == 0
        assert io.input_char() == ord("Q")
    return peak


@pytest.mark.parametrize("options", [{}, {"width": 1}, {"balance": True}])
def test_a_constant_reads_its_inputs(options: dict) -> None:
    for n in range(1, 13):
        for bit in "01":
            program = esolangs.generate("Nandypants", bit * (1 << n), **options).source
            rows = range(0, 1 << n, max(1, (1 << n) - 1))
            _assert_rows(program, n, bit * (1 << n), rows)
            # One loop over the reads is shorter from seven inputs.
            assert options or len(program) == min(
                8 * n + 11 + 2 * int(bit), 72 + (n - 7) * 2
            )


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14])
def test_banks_answer_dense_tables(n: int) -> None:
    table = dense(n)
    source = bank_lookup(table, range(n), n)
    steps = _assert_rows(source, n, table, range(0, 1 << n, (1 << n) // 32 + 1))
    # Eight reads an input, four commands a selector flag, and the jumps.
    assert steps <= 24 * n + 4 * (1 << bank_shape(n).selector) + 40


def test_banks_define_only_the_words_they_use() -> None:
    rng = Random(1847)
    table = "".join(f"{rng.randrange(12):04b}" for _ in range(64))
    source = bank_lookup(table, range(8), 8)
    _assert_rows(source, 8, table, range(256))


def test_banks_consume_ignored_bytes_in_order() -> None:
    """A leading, an interior and a trailing byte are dropped in one program."""
    inner, kept = dense(5), [1, 2, 4, 5, 6]
    table = "".join(
        inner[int("".join(f"{row:08b}"[i] for i in kept), 2)] for row in range(256)
    )
    source = bank_lookup(inner, kept, 8)
    assert len(source) == len(bank_lookup(inner, range(5), 5)) + 24
    _assert_rows(source, 8, table, range(256))


def test_interchangeable_inputs_step_along_a_row_of_answers() -> None:
    """Majority of 12 steps 13 answers; an ignored input is eight reads."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    source = esolangs.generate("Nandypants", majority).source
    assert len(source) == 220
    _assert_rows(source, 12, majority, range(0, 1 << 12, 97))
    # Parity of inputs 0, 1 and 2 ignores input 3.
    source = esolangs.generate("Nandypants", "1100001100111100").source
    assert "7}}7" + "/" * 15 in source


def test_a_walk_loops_one_block_a_state() -> None:
    adjacent = "".join(str(int("11" in f"{row:012b}")) for row in range(1 << 12))
    source = esolangs.generate("Nandypants", adjacent).source
    assert len(source) == 132
    _assert_rows(source, 12, adjacent, range(0, 1 << 12, 61))
