"""Tests for the Shakespeare Boolean generator."""

import random

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.languages.shakespeare.generator import _HEAD, _cast_pool, _packed
from esolangs.languages.shakespeare.interpreter import run
from esolangs.languages.shakespeare.stored import _play
from esolangs.languages.shakespeare.walk import walk_plays
from scripts.docs.evidence import construction_boundaries
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_halves_in_step,
    assert_interior_prefix_lookup,
    assert_saved_rows,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def _wrong_rows(table: str, program: str) -> int:
    n = len(table).bit_length() - 1
    wrong = 0
    for row in range(len(table)):
        bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
        stdin = esolangs.encode_inputs("Shakespeare", bits)
        io = ReadFirstIO(stdin + "Q", expected=n)
        run(program, io)
        got = io.getvalue()
        assert io.past_end == 0
        assert io.input_token() == "Q"
        wrong += esolangs.read_answer("Shakespeare", got) != table[row]
    return wrong


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert _wrong_rows(table, esolangs.generate("Shakespeare", table).source) == 0
        if table == "00":
            assert (
                sum(
                    len(esolangs.generate("Shakespeare", f"{v:08b}").source)
                    for v in range(256)
                )
                == 128076
            )


def test_random_tables_compute_their_rows() -> None:
    for n in (5, 6):
        noise = format(random.Random(n).getrandbits(2**n), f"0{2**n}b")
        for table in (noise, "01" * 2 ** (n - 1)):
            program = esolangs.generate("Shakespeare", table).source
            assert _wrong_rows(table, program) == 0


def test_stored_words_compute_their_rows() -> None:
    language = esolangs.Language("Shakespeare")
    for witness in construction_boundaries(language.name)["stored_words"]:
        table = witness.table()
        program = language.generate(table)
        assert isinstance(program.source, str)
        assert "Remember" in program.source
        assert_saved_rows(
            language, program, table, (0, 1, len(table) // 3, len(table) - 1)
        )


@pytest.mark.parametrize("size", range(2, 10))
def test_every_word_size_computes_its_rows(size: int) -> None:
    """Padding, ignored inputs and both ends of the naming fee."""
    rng = random.Random(size)
    for n, fee in ((2, 0), (4, 0), (5, 45)):
        table = format(rng.getrandbits(1 << n) | 1, f"0{1 << n}b")
        play = _play(table, [True] * n, size, fee, _cast_pool())
        assert _wrong_rows(table, play) == 0
        split = [True, False, *[True] * (n - 1)]
        half = len(table) // 2
        doubled = table[:half] * 2 + table[half:] * 2
        assert _wrong_rows(doubled, _play(table, split, size, fee, _cast_pool())) == 0


def test_one_number_holds_a_table_of_runs() -> None:
    """Both polarities fold constant runs of both bits."""
    table = "0" * 200 + "1" * 100 + "0110" * 5 + "1" * 120 + "01" * 4 + "0" * 64
    plays = [_packed(table, [True] * 9, invert=invert) for invert in (False, True)]
    for play in plays:
        assert play is not None
        assert "the product of the sum of joy and " in play
        assert _wrong_rows(table, play) == 0


def test_a_number_nested_past_the_parser_is_refused() -> None:
    assert _packed("0110" * 256, [True] * 10, invert=False) is None


def test_a_flipped_bit_is_caught() -> None:
    """Positive control: a program built for another table fails some row."""
    assert_analysis_complement("Shakespeare", "read_at")
    assert_analysis_complement("Shakespeare", "parity_bias", "0110100110010110")
    table = "01101001"
    flipped = "01101011"
    assert _wrong_rows(flipped, esolangs.generate("Shakespeare", table).source) > 0


def test_reads_loop_between_ignored_inputs() -> None:
    """Each run of four used inputs loops; the ignored one is a sentence."""
    kept = format(random.Random(8).getrandbits(256) | 1, "0256b")
    used = [True] * 4 + [False] + [True] * 4
    play = _play(kept, used, 4, 20, _cast_pool())
    assert play.count("Listen to your heart.") == 3
    for row in (0, 15, 16, 31, 240, 497, 511):
        bits = format(row, "09b")
        io = ReadFirstIO("".join(f"{bit}\n" for bit in bits) + "Q", expected=9)
        run(play, io)
        assert io.getvalue() == kept[int(bits[:4] + bits[5:], 2)]


def test_the_majority_polarity_packs_the_complement() -> None:
    """OR has one zero: its complement is the number 1, not 255 set bits."""
    play = _packed("01111111", [True] * 3, invert=False)
    assert play is not None
    assert len(esolangs.generate("Shakespeare", "01111111").source) < len(play)


def test_constant_audit_read_first_and_sentinel() -> None:
    from esolangs.languages.shakespeare.interpreter import _Machine

    for n in range(1, 13):
        rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(
                    "Shakespeare", bit * (1 << n), **options
                ).source
                if not options:
                    assert len(program) == 21 * n + 89 - int(bit)
                for row in rows:
                    io = ReadFirstIO(
                        esolangs.encode_inputs(
                            "Shakespeare", list(map(int, format(row, f"0{n}b")))
                        )
                        + "Q",
                        expected=n,
                    )
                    machine = _Machine(program, io)
                    steps = 0
                    while not machine.halted and steps <= n + 3:
                        machine.step()
                        steps += 1
                    assert machine.halted
                    assert io.getvalue() == bit
                    assert io.reads == n
                    assert io.input_char() == ord("\n")
                    assert io.input_char() == ord("Q")


def test_interior_prefix_lookup() -> None:
    assert_interior_prefix_lookup("Shakespeare", 2814)


def test_one_scene_walks_every_input() -> None:
    """Every numbering of the states, with inputs ignored anywhere."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(esolangs.generate("Shakespeare", adjacent).source) == 612
    rules = (
        lambda row: row & row >> 1 > 0,
        lambda row: row % 5 == 0,
        lambda row: row % 5 > 0,
        lambda row: row >> 3 == row >> 2 & 1 and row >> 1 & 1 == row & 1,
        lambda row: row.bit_count() % 3 > 1,
    )
    for rule in rules:
        rows = "".join(str(int(rule(row))) for row in range(16))
        found = machine(rows)
        assert found is not None
        for kept in ([0, 1, 2, 3], [1, 3, 4, 5], [0, 3, 6, 7]):
            n = kept[-1] + 2 if kept[0] else kept[-1] + 1
            table = "".join(
                rows[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)]
                for row in range(1 << n)
            )
            for play in walk_plays(found, n, kept, _HEAD):
                assert _wrong_rows(table, play) == 0
    # A wrong row in the table is seen.
    assert _wrong_rows("1" + table[1:], play) != _wrong_rows("0" + table[1:], play)


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Shakespeare", 1058)
