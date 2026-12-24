"""Tests for the Monotonic Boolfuck Boolean generator."""

import random
from pathlib import Path
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.monotonic_boolfuck import generator
from esolangs.languages.monotonic_boolfuck.walk import walks
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.cli_support import call_main
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_native_rows,
    assert_three_parts,
    assert_two_halves,
    three_input_corpus_size,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import SMALL_TABLES as TABLES


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        from esolangs.languages.monotonic_boolfuck.interpreter import run

        program = esolangs.generate("Monotonic Boolfuck", table).source
        assert_native_rows("Monotonic Boolfuck", table, program, run, sentinel="Q")
    _check_shared_non_symmetric_subtable()


def test_plain_cli_source_can_exceed_the_stream_cap(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    language = "Monotonic Boolfuck"
    table = f"{random.Random(0).getrandbits(64):064b}"
    source = call_main(["generate", "--plain", language, table], capsys)
    path = tmp_path / "program"
    assert path.write_text(source, encoding="utf-8") > 256
    monkeypatch.setattr("esolangs.cli.io._MAX_PROGRAM_BYTES", 256)
    for row in (0, 1):
        stdin = esolangs.encode_inputs(language, [0, 0, 0, 0, 0, row])
        output = call_main(["run", language, str(path)], capsys, stdin=stdin)
        assert esolangs.read_answer(language, output) == table[row]


def _check_constants() -> None:
    # Below n=4 only a table of the last input alone ships the tree.
    assert_analysis_complement("Monotonic Boolfuck", "subtree_ids", "0101")
    from esolangs.languages.monotonic_boolfuck.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            commands = 20 if n == 1 else 14 * n + 9 + 2 * int(bit)
            length = 20 if n == 1 else 3 * n + 19 + 2 * int(bit)
            bound = (
                13 + (length - 1).bit_length() + n.bit_length()
                if n == 1
                else 12
                + (length - 1).bit_length()
                + 2 * n.bit_length()
                + sum(i.bit_length() for i in range(1, n))
            )
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(
                    "Monotonic Boolfuck", bit * (1 << n), **options
                ).source
                assert len("".join(program.split())) == length
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    io = ReadFirstIO(f"{row:0{n}b}" + "Q", expected=n)
                    machine = _Machine("".join(program.split()), io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, commands, written=written)
                    assert (steps, written.bits) == (commands, bound)
                    assert io.getvalue() == bit
                    assert (machine.state.remaining, io.past_end) == (0, 0)
                    assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Monotonic Boolfuck") == 18889
    check_walks("Monotonic Boolfuck", walks, 4)


def _check_shared_non_symmetric_subtable() -> None:
    from esolangs.languages.monotonic_boolfuck.generator import _PRINT_BLOCK
    from esolangs.languages.monotonic_boolfuck.interpreter import _Machine, run
    from esolangs.runtime.brackets import BracketProgram
    from tests.support.witness_tables import mod3_narrow

    # Small tables never take the shared route; check every row where it wins.
    # Its inputs fall in two classes, whose count tape is withdrawn here, as is
    # the state walk.
    small = mod3_narrow(10)
    with (
        patch.object(generator, "counted_lookup", return_value=None),
        patch.object(generator, "signed_lookups", return_value=[]),
        patch.object(generator, "walk", return_value=None),
    ):
        shared = esolangs.generate("Monotonic Boolfuck", small).source
    assert isinstance(shared, str)
    assert shared.endswith("]]>" + _PRINT_BLOCK)
    assert_native_rows("Monotonic Boolfuck", small, shared, run, sentinel="Q")

    n = 16
    table = mod3_narrow(n)
    with (
        patch.object(generator, "counted_lookup", return_value=None),
        patch.object(generator, "signed_lookups", return_value=[]),
        patch.object(generator, "walk", return_value=None),
    ):
        source = esolangs.generate("Monotonic Boolfuck", table).source
    assert isinstance(source, str)
    assert len(source) == 3212
    # Prefixes 00 and 11 have the same residual, but suffix order matters.
    block = 1 << (n - 2)
    assert table[:block] == table[3 * block :]
    assert table[1] != table[32]
    program = BracketProgram.parse(source)
    for row in (0, 1, 32, 21845, 43690, 3 * block + 1, 3 * block + 32, 65535):
        io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
        machine = _Machine(program, io)
        count_steps(machine, 10_000_000)
        assert io.getvalue() == table[row]
        assert machine.state.remaining == io.past_end == 0
        assert io.input_char() == ord("Q")


def _rows(program: str, n: int) -> tuple[str, int, int]:
    """Run every row: the answers, the longest run and the most written bits."""
    from esolangs.languages.monotonic_boolfuck.interpreter import _Machine

    answers, longest, widest = [], 0, 0
    for row in range(1 << n):
        io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
        machine = _Machine(program, io)
        written = WrittenState(machine.workspace_snapshot())
        longest = max(longest, count_steps(machine, 10_000, written=written))
        widest = max(widest, written.bits)
        answers.append(io.getvalue())
        assert machine.state.remaining == io.past_end == 0
        assert io.input_char() == ord("Q")
    return "".join(answers), longest, widest


@pytest.mark.medium
@pytest.mark.parametrize("ignored", [(), (0,), (1, 2), (4,), (6,)])
def test_word_tree_folds_and_ignored_inputs(ignored: tuple[int, ...]) -> None:
    """Equal halves, constant words and gaps before, inside and after the words."""
    from esolangs.languages.monotonic_boolfuck import generator

    rng = random.Random(len(ignored))
    word = "".join(rng.choice("01") for _ in range(8))
    other = "".join(rng.choice("01") for _ in range(16))
    n = 6 + len(ignored)
    used = [i for i in range(n) if i not in ignored]
    for core in (
        other + word + "10110100" + word[::-1] + "01" * 4 + other[::-1],
        "1" * 32 + other + word * 2,
        (word + "0" * 8) * 2 + other + "1" * 16,
    ):
        table = "".join(
            core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
            for row in range(1 << n)
        )
        program = generator._words(table, n, used)
        answers, _, _ = _rows(program, n)
        assert answers == table


def test_word_tree_ships_from_five_inputs() -> None:
    from esolangs.languages.monotonic_boolfuck.generator import _WORD_PRINT

    table = format(random.Random(1847).getrandbits(32), "032b")
    for n, words in ((4, False), (5, True)):
        source = esolangs.generate("Monotonic Boolfuck", table[: 1 << n]).source
        assert isinstance(source, str)
        assert source.endswith(_WORD_PRINT) == words


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 9,837 chars as one lookup."""
    assert_two_halves("Monotonic Boolfuck", 1311)
    # Three tables of four inputs xored: 1,229 chars as two lookups.
    assert_three_parts("Monotonic Boolfuck", 637)
