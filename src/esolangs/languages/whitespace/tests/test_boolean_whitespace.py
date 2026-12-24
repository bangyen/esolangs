"""Tests for the Whitespace Boolean generator."""

from collections.abc import Iterator
from pathlib import Path

import pytest

import esolangs
from esolangs import run
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.whitespace.generator import _walks
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.cli_support import call_main
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    assert_interior_prefix_lookup,
    constant_programs,
    evaluate_generated,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import asymmetric


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
            _check_power_steps()
            _check_walks()
        assert_every_row("Whitespace", table)


def _check_constants() -> None:
    assert_analysis_complement("Whitespace", "read_at")
    from esolangs.languages.whitespace.generator import _END
    from esolangs.languages.whitespace.interpreter import _Machine

    for n, bit, _options, program in constant_programs("Whitespace", range(1, 13)):
        assert len(program) == 7 * n + 11 + int(bit)
        assert program.endswith(_END)
        peak = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Whitespace", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "\n7\n", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 2 * n + 3, written=written)
            assert steps == 2 * n + 3
            peak = max(peak, written.bits)
            assert written.bits <= 5 + (2 * n + 3).bit_length() + (2 * n).bit_length()
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_num() == 7
        assert peak == 5 + (2 * n + 3).bit_length() + (2 * n).bit_length()
    assert (
        sum(len(esolangs.generate("Whitespace", f"{v:08b}").source) for v in range(256))
        == 22305
    )


def _check_power_steps() -> None:
    from esolangs.languages.whitespace.generator import whitespace
    from esolangs.languages.whitespace.interpreter import _Machine

    for n in (1, 2, 3, 5, 8):
        size = 1 << n
        # Symmetric tables count set inputs; asymmetric ones keep the powers.
        tables = ["0" * (size - 1) + "1", "1" + "0" * (size - 2) + "1", *asymmetric(n)]
        # Every single essential position covers ignored reads before/after it.
        tables += [
            "".join(str((row >> (n - 1 - i)) & 1) for row in range(size))
            for i in range(n)
        ]
        for table in tables:
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Whitespace", table, **options).source
                assert program == whitespace(table)
                # Exact saved bytes execute; stripping command terminators is invalid.
                assert program.endswith("\n")
                for row in (0, size // 3, size - 1):
                    stdin = "\n".join(f"{row:0{n}b}") + "\n7\n"
                    io = ScriptedIO(stdin)
                    machine = _Machine(program, io)
                    count_steps(machine, 1_000_000)
                    assert io.getvalue() == table[row]
                    assert io.reads == n
                    assert io.past_end == 0
                    assert io.input_num() == 7
    saved = Path(__file__).parents[1] / "whitespace.txt"
    for source in (saved, saved.read_text()):
        assert run("Whitespace", source, stdin="0\n1\n").unwrap().output == "0"


@pytest.mark.parametrize("table", ["01", "0101", "0011", "0000", "0110"])
def test_exact_saved_commands_preserve_the_final_line_feed(
    tmp_path: Path, table: str
) -> None:
    from esolangs.languages.whitespace.generator import whitespace

    source = whitespace(table)
    path = tmp_path / "program.ws"
    path.write_bytes(source.encode())
    assert_every_row("Whitespace", table, program=path)


def test_cli_exports_exact_command_bytes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from esolangs.languages.whitespace.generator import whitespace

    output = call_main(["generate", "Whitespace", "0110"], capsys)
    assert output == whitespace("0110")
    path = tmp_path / "generated.ws"
    path.write_bytes(output.encode())
    assert run("Whitespace", path, stdin="0\n1\n").unwrap().output == "1"


def test_interior_prefix_lookup() -> None:
    assert_interior_prefix_lookup("Whitespace", 303)
    _check_one_run_under_a_zero_top()
    _check_many_runs_stay_poly_n()


def _check_many_runs_stay_poly_n() -> None:
    from esolangs.languages.whitespace.generator import _folded_push

    # 16 runs at n=10 exceeds the n-run cap, keeping K and steps O(n^2).
    table = ("0" * 64 + "1" * 64) * 8
    assert _folded_push(table) is None


def _check_one_run_under_a_zero_top() -> None:
    """A folded one run is -1 only at the top; below a zero top it is 2**L - 1.

    Complementing the top input moves this table's zero run to the top, and
    the shipped fold once printed 1 on all 128 rows below it.
    """
    table = "0" * 129 + "1" * 127
    artifact = esolangs.generate("Whitespace", table)
    for row in (0, 1, 127, 128, 129, 255):
        stdin = artifact.bind(list(map(int, f"{row:08b}"))).stdin
        output = run("Whitespace", artifact.source, stdin=stdin).unwrap().output
        assert output == table[row], row


def _check_walks() -> None:
    """Two adjacent ones, and runs of ones by threes, at n=8 in characters."""
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 155),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, 265),
    ):
        table = "".join(str(int(rule(row))) for row in range(256))
        assert len(esolangs.generate("Whitespace", table).source) == size
        assert evaluate_generated("Whitespace", table) == table
    # The third of eight inputs is ignored; the rest have two adjacent ones.
    kept = [row >> 6 << 5 | row & 31 for row in range(256)]
    table = "".join(str(int(row & row >> 1 > 0)) for row in kept)
    assert evaluate_generated("Whitespace", table) == table


@pytest.mark.medium
def test_walks_answer_from_either_end_and_in_step() -> None:
    def programs(table: str, n: int) -> Iterator[str]:
        used = essential_inputs(table, n)
        return _walks(read_at(table, used, n), n, used)

    check_walks("Whitespace", programs, 3)
