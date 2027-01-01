"""Tests for the Whitespace Boolean generator."""

import random
from pathlib import Path

import pytest

import esolangs
from esolangs import run
from esolangs.generation.wrap import balance_score
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_every_row,
    constant_programs,
    evaluate_generated,
)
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
        == 22415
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
                if options.get("balance"):
                    # The squarest route; never less square than the default.
                    assert balance_score(program) <= balance_score(whitespace(table))
                else:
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


def _check_walks() -> None:
    """Two adjacent ones, and runs of ones by threes, at n=8 in characters."""
    for rule, size in (
        (lambda row: row & row >> 1 > 0, 192),
        (lambda row: (row & ~(row >> 1)).bit_count() % 3 == 1, 313),
    ):
        table = "".join(str(int(rule(row))) for row in range(256))
        assert len(esolangs.generate("Whitespace", table).source) == size
        assert evaluate_generated("Whitespace", table) == table
    # The third of eight inputs is ignored; the rest have two adjacent ones.
    kept = [row >> 6 << 5 | row & 31 for row in range(256)]
    table = "".join(str(int(row & row >> 1 > 0)) for row in kept)
    assert evaluate_generated("Whitespace", table) == table


@pytest.mark.medium
def test_balance_chunks_the_literal() -> None:
    """A balanced 10-input table pushes its literal in chunks: 63 lines at
    most 122 wide, against the default's one line 1,021 wide, every row
    answered."""
    rng = random.Random(4252)
    table = "".join(rng.choice("01") for _ in range(1 << 10))
    program = esolangs.generate("Whitespace", table, balance=True)
    rows = str(program.source).split("\n")
    assert (len(rows), max(map(len, rows))) == (63, 122)
    assert (
        max(map(len, str(esolangs.generate("Whitespace", table).source).split("\n")))
        > 1000
    )
    for row in range(1 << 10):
        assert program.evaluate(list(map(int, f"{row:010b}"))).answer == table[row]


class _SeenHeap(dict[int, int]):
    """A heap that records every address stored, cleared or retrieved."""

    def __init__(self) -> None:
        super().__init__()
        self.seen: set[int] = set()

    def get(self, key, default=None):  # type: ignore[override]
        self.seen.add(key)
        return super().get(key, default)

    def __setitem__(self, key: int, value: int) -> None:
        self.seen.add(key)
        super().__setitem__(key, value)

    def pop(self, key, *default):  # type: ignore[override]
        self.seen.add(key)
        return super().pop(key, *default)


@pytest.mark.medium
def test_no_heap_address_is_negative() -> None:
    """Reference VM.hs never returns from a store below address 0.

    Every row of every table through n=3, then sampled rows of larger tables
    covering each route and ignored inputs on each.
    """
    from esolangs.languages.whitespace.interpreter import _Machine

    rng = random.Random(1231)
    tables = [f"{v:0{1 << n}b}" for n in (1, 2, 3) for v in range(1 << (1 << n))]
    for n in range(4, 11):
        size = 1 << n
        tables += [*asymmetric(n), "0" * (size - 1) + "1"]
        tables += ["".join(rng.choice("01") for _ in range(size)) for _ in range(4)]
    # A walk with the third of eight inputs ignored.
    kept = [row >> 6 << 5 | row & 31 for row in range(256)]
    tables.append("".join(str(int(row & row >> 1 > 0)) for row in kept))
    for table in tables:
        n = len(table).bit_length() - 1
        program = esolangs.generate("Whitespace", table).source
        rows = range(len(table)) if n <= 3 else rng.sample(range(len(table)), 4)
        for row in rows:
            stdin = esolangs.encode_inputs("Whitespace", list(map(int, f"{row:0{n}b}")))
            io = ScriptedIO(stdin)
            machine = _Machine(program, io)
            heap = machine.heap = _SeenHeap()
            count_steps(machine, 1_000_000)
            assert io.getvalue() == table[row]
            assert min(heap.seen) >= 0, (table, row)
