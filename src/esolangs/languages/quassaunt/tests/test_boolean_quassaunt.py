"""Tests for the Quassaunt Boolean generator."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.quassaunt import generator
from esolangs.languages.quassaunt.generator import _BIND_BYTES, quassaunt
from esolangs.languages.quassaunt.interpreter import _Machine, run
from esolangs.languages.quassaunt.tests.resource_witnesses import balanced_size_witness
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_every_row,
    assert_saved_rows,
    evaluate_generated,
    measure_run,
)

#: Every one- and two-input table; a diagram's sharing bugs show here first.
from tests.support.witness_tables import SMALL_TABLES as TABLES


def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        assert_every_row("Quassaunt", table)


#: Two five-bit numbers, interleaved, are equal: ten reduced nodes a level
#: and no two inputs interchangeable, so the record program still wins.
_EQUAL = "".join(str(int((row & 0x2AA) >> 1 == row & 0x155)) for row in range(1 << 10))


def test_equal_subtables_share_one_node() -> None:
    from esolangs.generation.helpers import short_name

    with (
        patch.object(generator, "signed_sums", return_value=[]),
        # Its first eight inputs leave two tables, so two strings beat it too.
        patch.object(generator, "chained_lookups", return_value=[]),
        # And so does the walk over ten states a level.
        patch.object(generator, "walks", return_value=[]),
    ):
        # A projection is read straight, so a table that is not one is used.
        assert_analysis_complement(
            "Quassaunt", "subtree_ids", _EQUAL, rows=(0, 1, 682, 1023)
        )
        assert generator.short_name is short_name
        with patch.object(
            generator,
            "short_name",
            side_effect=lambda index, alphabet: short_name(min(index, 3), alphabet),
        ) as aliased:
            # Aliased names store one record over another.
            with pytest.raises(esolangs.ProgramError):
                evaluate_generated("Quassaunt", _EQUAL)
            assert aliased.called

        equal = generator.quassaunt(_EQUAL)
        assert (
            equal.count("%%Ifdisjoint") == 2
        )  # One in the loader, one in the dispatcher.
    _check_store_loop()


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


@pytest.mark.parametrize("n", [1, 3, 8, 12])
@pytest.mark.parametrize("bit", "01")
def test_constants_read_every_input(n: int, bit: str) -> None:
    program = generator.quassaunt(bit * (1 << n))
    if n == 8:
        assert len(program) == 116
    for stdin in ("0" * n, "1" * n, ("01" * n)[:n]):
        io = ScriptedIO(stdin + "Q")
        run(program, io)
        assert io.getvalue() == bit
        assert io.input_char() == ord("Q")


def _check_store_loop() -> None:

    table = _EQUAL
    baseline_steps = {}
    for options in ({}, {"width": 1}, {"balance": True}):
        # The tree's stores: a weighted sum and two halves ship shorter.
        with (
            patch.object(generator, "signed_sums", return_value=[]),
            patch.object(generator, "chained_lookups", return_value=[]),
            patch.object(generator, "walks", return_value=[]),
        ):
            program = esolangs.generate("Quassaunt", table, **options).source
        for row in (0, 1, 1023):
            io = ReadFirstIO(f"{row:010b}Q", expected=10)
            machine = _Machine(program, io)
            steps, _measured = measure_run(machine)
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_char() == ord("Q")
            assert not machine.globals["##Errormessage"]
            assert machine.globals["[_x]"] == frozenset({""})
            if not options:
                baseline_steps[row] = steps
            else:
                assert steps == baseline_steps[row] + 2 * program.split().count(
                    "%%Concatenate"
                )
    assert sum(len(generator.quassaunt(f"{v:08b}")) for v in range(256)) == 89431


@pytest.mark.medium
@pytest.mark.parametrize("n", [8, 9, 12, 16])
def test_balanced_size_witness_runs(n: int) -> None:
    table = balanced_size_witness(n)
    program = esolangs.generate("Quassaunt", table)
    for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
        stdin = esolangs.encode_inputs("Quassaunt", list(map(int, f"{row:0{n}b}")))
        assert (
            esolangs.run("Quassaunt", program.source, stdin=stdin).unwrap().output
            == table[row]
        )


@pytest.mark.parametrize("ignored", [None, 0, 12])
def test_byte_symbols_answer_from_twelve_inputs(ignored: int | None) -> None:
    """The table holds every byte value."""
    n = 13 if ignored is not None else 12
    rng = random.Random(12)
    cells = [*range(256), *(rng.randrange(256) for _ in range(256))]
    rows = "".join(f"{cell:08b}" for cell in rng.sample(cells, 512))
    table = rows
    if ignored is not None:
        low = n - 1 - ignored
        table = "".join(
            rows[(row >> low + 1 << low) | row & (1 << low) - 1]
            for row in range(1 << n)
        )
    program = quassaunt(table)
    assert _BIND_BYTES in program
    for row in (0, (1 << n) - 1, *rng.sample(range(1 << n), 6)):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(program, io)
        for _ in range(20_000):
            if machine.halted:
                break
            machine.step()
        assert machine.halted
        assert io.getvalue() == table[row]


def _counted(n: int, sizes: tuple[int, ...], answers: str) -> str:
    """The table answering by each run of inputs' count of ones, first run high."""
    table = []
    for row in range(1 << n):
        bits, index = f"{row:0{n}b}", 0
        for size in sizes:
            index = index * (size + 1) + bits[:size].count("1")
            bits = bits[size:]
        table.append(answers[index])
    return "".join(table)


@pytest.mark.parametrize(
    ("n", "sizes", "answers", "size", "tails"),
    [
        (12, (12,), "0000000111111", 358, 1),
        (8, (4, 4), "0110100110010110100101101", 546, 24),
        (3, (1, 1, 1), "01101011", 359, 5),
    ],
    ids=["majority", "two-classes", "three-inputs"],
)
def test_set_inputs_drop_their_weight_from_the_answers(
    n: int, sizes: tuple[int, ...], answers: str, size: int, tails: int
) -> None:
    """Majority at n=12 was 2,485 characters; all 256 three-input tables 212,776."""
    table = _counted(n, sizes, answers)
    program = quassaunt(table)
    assert len(program) == size
    assert program.count("%%Tail") == tails
    assert program.count("%%Inputchar") == 1
    for row in range(0, 1 << n, 1 + (1 << n) // 256):
        io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
        run(program, io)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")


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
    assert ("@@[0]" in program) == (3 in ignored)
    for row in range(1 << n):
        io = ReadFirstIO(f"{row:08b}Q", expected=n)
        run(program, io)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")
