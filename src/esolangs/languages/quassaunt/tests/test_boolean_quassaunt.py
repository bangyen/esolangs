"""Tests for the Quassaunt Boolean generator."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.quassaunt import generator
from esolangs.languages.quassaunt.generator import _chunked, _horner, quassaunt
from esolangs.languages.quassaunt.interpreter import _Machine, run
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    measure_run,
)

#: Every one- and two-input table; a diagram's sharing bugs show here first.
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Quassaunt", table)


@pytest.mark.parametrize("n", [7, 8])
def test_a_symbol_answers_its_eight_rows(n: int) -> None:
    """The route is the shortest from n=12; an ignored input is among the last three."""
    rows = f"{random.Random(1847).getrandbits(1 << n):0{1 << n}b}"
    table = "".join(rows[row >> 2 << 1 | row & 1] for row in range(2 << n))
    program = _chunked(table, n + 1, [*range(n - 1), n], 3)
    assert program is not None
    for row in random.Random(n).sample(range(2 << n), 48):
        output = esolangs.run("Quassaunt", program, stdin=f"{row:0{n + 1}b}")
        assert output.unwrap().output == table[row]


def test_a_built_drop_code_answers_when_every_input_counts() -> None:
    """None with an ignored input; else every row it is run on answers."""
    n = 8
    table = f"{random.Random(1847).getrandbits(1 << n):0{1 << n}b}"
    assert _horner(table, n, [*range(n - 1)]) is None
    program = _horner(table, n, [*range(n)])
    assert program is not None
    for row in random.Random(n).sample(range(1 << n), 48):
        output = esolangs.run("Quassaunt", program, stdin=f"{row:0{n}b}")
        assert output.unwrap().output == table[row]


@pytest.mark.parametrize("ignored", [None, 0, 4])
def test_named_chunks_answer_in_every_layout(ignored: int | None) -> None:
    """Only a balanced program cuts a word, which adds its joins alone."""
    used = 8
    rows = f"{random.Random(1847).getrandbits(1 << used):0{1 << used}b}"
    n, table = used, rows
    if ignored is not None:
        n, low = used + 1, used - ignored
        table = "".join(
            rows[(row >> low + 1 << low) | row & (1 << low) - 1]
            for row in range(1 << n)
        )
    program = quassaunt(table)
    assert "@@[110]" in program
    default: dict[int, int] = {}
    for options in ({}, {"width": 1}, {"balance": True}):
        source = str(esolangs.generate("Quassaunt", table, **options).source)
        joins = source.split().count("%%Concatenate") - program.split().count(
            "%%Concatenate"
        )
        assert bool(joins) == ("balance" in options)
        for row in random.Random(n).sample(range(1 << n), 12):
            io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
            machine = _Machine(source, io)
            steps, _measured = measure_run(machine)
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_char() == ord("Q")
            assert steps == default.setdefault(row, steps) + 2 * joins


def test_every_small_table_keeps_its_size() -> None:
    assert sum(len(quassaunt(f"{v:08b}")) for v in range(256)) == 91180


@pytest.mark.medium
def test_balance_cuts_words_wider_than_the_square() -> None:
    """A balanced form is narrower than the default's longest word."""
    language = esolangs.Language("Quassaunt")
    for witness in construction_boundaries(language.name)["compact_balance_word_cut"]:
        table = witness.table()
        default = language.generate(table).source
        with patch.object(generator, "_cut", wraps=generator._cut) as cut:
            balanced = language.generate(table, balance=True)
        # Parity's longest word is a node body; random n=16's is a packed chunk.
        assert cut.called
        assert max(map(len, balanced.source.splitlines())) < max(
            map(len, default.split())
        )
        assert_saved_rows(language, balanced, table, (0, 1, len(table) - 1))


@pytest.mark.parametrize("ignored", [(0,), (3,), (7,), (0, 3, 7)])
def test_ignored_inputs_are_read_in_place(ignored: tuple[int, ...]) -> None:
    """Only a read between two weighed inputs is a stored step."""
    n = 8
    kept = [i for i in range(n) if i not in ignored]
    counts = "010011"[: len(kept) + 1].ljust(len(kept) + 1, "1")
    table = "".join(
        counts[sum(row >> (n - 1 - i) & 1 for i in kept)] for row in range(1 << n)
    )
    program = quassaunt(table)
    assert program.startswith("%%Inputchar ") == (0 in ignored)
    assert ("%%Inputchar %%Swap %%Head" in program) == (7 in ignored)
    # An empty string of code between two names: a step that drops nothing.
    assert ("@@[] @@ @@[] " in program) == (3 in ignored)
    for row in range(1 << n):
        io = ReadFirstIO(f"{row:08b}Q", expected=n)
        run(program, io)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")
