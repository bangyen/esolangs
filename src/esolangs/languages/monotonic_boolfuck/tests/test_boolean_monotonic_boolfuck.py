"""Tests for the Monotonic Boolfuck Boolean generator."""

import random
from pathlib import Path

import pytest

import esolangs
from esolangs.languages.monotonic_boolfuck import generator
from esolangs.languages.monotonic_boolfuck.walk import walk
from scripts.benchmark import WrittenState
from tests.support.cli_support import call_main
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_native_rows,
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
    from esolangs.languages.monotonic_boolfuck.interpreter import _Machine

    for n in range(1, 13):
        for bit in "01":
            # From two inputs a loop reads a byte a pass.
            length = 20 if n == 1 else 3 * n + 19 + 2 * int(bit)
            taken = 20 if n == 1 else 14 * n + 9 + 2 * int(bit)
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate(
                    "Monotonic Boolfuck", bit * (1 << n), **options
                ).source
                source = "".join(program.split())
                assert len(source) == length
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    io = ReadFirstIO(f"{row:0{n}b}" + "Q", expected=n)
                    machine = _Machine(source, io)
                    assert count_steps(machine, taken) == taken
                    assert io.getvalue() == bit
                    assert (machine.state.remaining, io.past_end) == (0, 0)
                    assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Monotonic Boolfuck") == 20488
    check_walks("Monotonic Boolfuck", lambda table, n: [walk(table, n) or ""], 1)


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
        program = generator._words(core, used, n)
        answers, _, _ = _rows(program, n)
        assert answers == table


def test_a_tree_writes_the_words_from_five_inputs() -> None:
    from esolangs.languages.monotonic_boolfuck.generator import _WORD_PRINT

    table = format(random.Random(1).getrandbits(32), "032b")
    for n, tree in ((4, False), (5, True)):
        source = esolangs.generate("Monotonic Boolfuck", table[: 1 << n]).source
        assert isinstance(source, str)
        assert source.endswith(_WORD_PRINT)
        assert ("]>[>" in source) == tree
