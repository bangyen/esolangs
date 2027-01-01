"""Tests for the Shakespeare Boolean generator."""

import random

import esolangs
from esolangs.generation.machine import machine
from esolangs.languages.shakespeare.generator import _HEAD, _cast_pool
from esolangs.languages.shakespeare.interpreter import run
from esolangs.languages.shakespeare.stored import PRIMES, stored_play
from esolangs.languages.shakespeare.tests.plain import plain
from esolangs.languages.shakespeare.tests.spl2c_oracle import refusal
from esolangs.languages.shakespeare.walk import walk_play
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_saved_rows,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES


def _wrong_rows(table: str, program: str) -> int:
    n = len(table).bit_length() - 1
    wrong = 0
    for row in range(len(table)):
        bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
        stdin = esolangs.encode_inputs("Shakespeare", bits)
        io = ReadFirstIO(stdin + "\nQ", expected=n)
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
                == 152344
            )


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


def test_words_skip_ignored_inputs() -> None:
    """A last word that is short, and named words, with an input ignored."""
    rng = random.Random(2)
    for n in (2, 4, 7):
        table = format(rng.getrandbits(1 << n) | 1, f"0{1 << n}b")
        half = len(table) // 2
        doubled = table[:half] * 2 + table[half:] * 2
        for size in PRIMES:
            play = stored_play(table, [True] * n, _cast_pool(), size)
            assert _wrong_rows(table, play) == 0
            used = [True, False, *[True] * (n - 1)]
            play = stored_play(table, used, _cast_pool(), size)
            assert _wrong_rows(doubled, play) == 0


def test_one_scene_walks_every_input() -> None:
    """With inputs ignored anywhere."""
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(esolangs.generate("Shakespeare", adjacent).source) == 646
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
            play = walk_play(found, n, kept, _HEAD)
            assert _wrong_rows(table, play) == 0
    # A wrong row in the table is seen.
    assert _wrong_rows("1" + table[1:], play) != _wrong_rows("0" + table[1:], play)


def test_spl2c_compiles_every_play() -> None:
    """The page allows more than spl2c 1.2.1; plays use only what both accept.

    ``You are joy.`` and ``Remember joy.`` are the page's (the interpreter's
    Decisions) but not spl2c's, whose constants take an article.
    """
    rng = random.Random(5)
    tables = [format(v, f"0{1 << n}b") for n in (1, 2) for v in range(1 << (1 << n))]
    tables += [format(rng.getrandbits(1 << n), f"0{1 << n}b") for n in range(3, 10)]
    tables += ["".join(str(row.bit_count() % 2) for row in range(1 << 10))]
    for table in tables:
        assert refusal(plain(table)) is None
        for mode in ({}, {"balance": True}, {"width": 40}):
            source = esolangs.generate("Shakespeare", table, **mode).source
            assert refusal(source) is None, (table, mode, refusal(source))
    # Control: the forms the generator used before 2026-12-31.
    for before in ("You are joy.", "Remember joy.", "You are the sum of I and you."):
        assert refusal(f"{_HEAD}Ajax:{before}") is not None
    assert refusal(f"{_HEAD}Ajax:You joy.Remember a joy.") is None
