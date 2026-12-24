"""Tests for the Pilas Boolean generator."""

import random
from collections.abc import Callable, Iterable

import pytest

import esolangs
from esolangs.generation.machine import machine
from esolangs.languages.pilas import lookup
from esolangs.languages.pilas.interpreter import _Machine, run
from esolangs.languages.pilas.lookup import stored_lookup
from esolangs.languages.pilas.walk import looped_walk
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.execution import run_observed
from tests.support.generator_support import (
    three_input_corpus_size,
)
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import row_bits


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        n = len(table).bit_length() - 1
        if table == "01101001":
            assert three_input_corpus_size("Pilas") == 22446

        class ReadFirstIO(ScriptedIO):
            inputs = n

            def _write(self, value):
                assert self.progress() == self.inputs
                super()._write(value)

        program = esolangs.generate("Pilas", table).source
        for row in range(len(table)):
            bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
            stdin = esolangs.encode_inputs("Pilas", bits)
            got = run_observed("Pilas", program, stdin=stdin, timeout=5).output
            io = ReadFirstIO(stdin + "7")
            run(program, io)
            assert io.getvalue() == table[row]
            assert io.progress() == n
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            # The answer as the contract reads it, not the raw output.
            assert esolangs.read_answer("Pilas", got) == table[row], (table, row)


def _check_constants() -> None:
    for n in range(1, 13):
        keep = n  # every read stays on the stack

        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("Pilas", bit * (1 << n), **options).source
                if not options:
                    assert len(program) == 3 * n + 13 - 2 * keep + 2 * int(bit)
                for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                    stdin = esolangs.encode_inputs(
                        "Pilas", list(map(int, f"{row:0{n}b}"))
                    )
                    io = ReadFirstIO(stdin + "7", expected=n)
                    machine = _Machine(program, io)
                    written = WrittenState(machine.workspace_snapshot())
                    steps = count_steps(machine, 1999, written=written)
                    assert machine.state.stks[0] == tuple(
                        48 + value for value in list(map(int, f"{row:0{n}b}"))[:keep]
                    )
                    assert io.getvalue() == bit
                    assert io.past_end == 0
                    assert io.input_char() == ord("7")
                    if not options:
                        assert steps == 4 * n - 2 * keep + 15 + 4 * int(bit)
                        assert (
                            written.bits
                            <= 6 * keep
                            + 14
                            + (3 * n + 10).bit_length()
                            + n.bit_length()
                        )


@pytest.mark.parametrize("counted", range(5))
def test_lookup_answers_however_many_inputs_are_counted(
    counted: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Counted and uncounted blocks, with an ignored input in each phase."""
    monkeypatch.setattr(lookup, "_counted", lambda _: counted)
    core = "".join(random.Random(counted).choices("01", k=64))
    for ignored in (None, 0, 3, 6):
        n = 6 if ignored is None else 7
        rows = [row_bits(row, n) for row in range(1 << n)]
        table = "".join(
            core[int("".join(str(b) for i, b in enumerate(bits) if i != ignored), 2)]
            for bits in rows
        )
        program = stored_lookup(table, n)
        assert program is not None
        sample = random.Random(counted).sample(range(1 << n), 12)
        assert "." not in program[: program.rindex(",")]
        assert _answers(program, n, sample) == "".join(table[row] for row in sample)


def _answers(program: str, n: int, rows: Iterable[int]) -> str:
    out = ""
    for row in rows:
        io = ScriptedIO(esolangs.encode_inputs("Pilas", row_bits(row, n)))
        run(program, io)
        out += io.getvalue()
    return out


def test_walks_answer_at_every_size() -> None:
    """Machines from two states to the most a number below 48 allows."""
    rng = random.Random(20261224)
    sizes = set()
    for n, states in ((1, 2), (2, 3), (3, 4), (5, 8), (7, 14), (8, 24)):
        moves = [[rng.randrange(states) for _ in range(states)] for _ in "01"]
        reached = [0]
        for _ in range(n):
            reached = [moves[bit][at] for at in reached for bit in (0, 1)]
        table = "0" + "".join("01"[at & 1] for at in reached)[1:-1] + "1"
        backwards = "".join(
            table[int(f"{row:0{n}b}"[::-1], 2)] for row in range(1 << n)
        )
        found = machine(backwards, 24)
        program = looped_walk(table, n)
        if found is None:
            assert program is None
            continue
        assert program is not None
        sizes.add(len(found.answers))
        rows = rng.sample(range(1 << n), min(8, 1 << n))
        assert _answers(program, n, rows) == "".join(table[row] for row in rows)
    assert min(sizes) == 2
    assert max(sizes) > 8


@pytest.mark.parametrize(
    ("rule", "size"),
    [
        (lambda bits: bits.count("1") % 2 == 1, 82),
        (lambda bits: "11" in bits, 106),
        (lambda bits: bits.count("1") > 6, 212),
    ],
)
def test_twelve_inputs_are_walked(rule: Callable[[str], bool], size: int) -> None:
    table = "".join(str(int(rule(f"{row:012b}"))) for row in range(1 << 12))
    program = esolangs.generate("Pilas", table).source
    assert len(program) == size
    rows = (0, 1, 1365, 2048, 2049, 3315, 4095)
    assert _answers(program, 12, rows) == "".join(table[row] for row in rows)
