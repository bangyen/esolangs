"""Every generated Subleq program stops on a negative jump, never off the end.

The page stops a run only on a jump to ``-1`` "(or any other negative
address)"; the common implementations (Rosetta Code's task) halt only on a
negative instruction pointer, and memory past the loaded image reads as
zero, so a run off the end fetches ``0 0 0`` and starts again at cell 0.
The interpreter also halts there (a Decision the page leaves open); these
tests run every program under the common model and expect the same answers.
"""

import random
from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from unittest.mock import patch

import pytest

import esolangs
from esolangs import ExecutionLimits
from esolangs.languages.subleq import interpreter
from tests.support.witness_tables import witnesses

LANGUAGE = esolangs.Language("Subleq")
LIMITS = ExecutionLimits(max_steps=200_000)

_step = interpreter._Machine.step


def _zero_extended_step(machine: interpreter._Machine) -> None:
    """Fetch past the image as zeros, so a run off the end goes on."""
    if machine.pc >= 0 and machine.pc + 3 > len(machine.cells):
        machine.cells.extend([0] * (machine.pc + 3 - len(machine.cells)))
    _step(machine)


@contextmanager
def _zero_memory() -> Generator[None]:
    """Halt only on a negative jump, memory past the image reading as zero."""
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(
                interpreter._Machine, "halted", property(lambda machine: machine.pc < 0)
            )
        )
        stack.enter_context(
            patch.object(interpreter._Machine, "step", _zero_extended_step)
        )
        yield


def _output(program: str, stdin: str, *, zero: bool) -> str | None:
    """The run's output, under the zero-memory model when ``zero``."""
    with _zero_memory() if zero else ExitStack():
        try:
            return LANGUAGE.run(program, stdin=stdin, limits=LIMITS).unwrap().output
        except esolangs.EsolangError:
            return None


def _wrong(tables: list[str], *, balance: bool, rows: int | None = None) -> int:
    """Rows answered as the table says by the interpreter but not the model."""
    draw = random.Random(31)
    wrong = 0
    for table in tables:
        n = len(table).bit_length() - 1
        program = str(LANGUAGE.generate(table, balance=balance).source)
        picked = range(len(table))
        if rows is not None and len(table) > rows:
            picked = draw.sample(picked, rows)
        for row in picked:
            stdin = f"{row:0{n}b}"
            assert _output(program, stdin, zero=False) == table[row]
            wrong += _output(program, stdin, zero=True) != table[row]
    return wrong


def _sampled(arities: range, count: int, seed: int) -> list[str]:
    draw = random.Random(seed)
    return [
        "".join(draw.choice("01") for _ in range(1 << n))
        for n in arities
        for _ in range(count)
    ]


@pytest.mark.medium
@pytest.mark.parametrize("balance", [False, True])
def test_every_table_to_n3_answers_with_zero_memory(*, balance: bool) -> None:
    """Every row of every table to n = 3; witnesses and random tables to n = 12."""
    small = [f"{v:0{1 << n}b}" for n in (1, 2, 3) for v in range(1 << (1 << n))]
    assert _wrong(small, balance=balance) == 0
    larger = [t for n in range(4, 7) for t in witnesses(n)]
    larger += _sampled(range(4, 13), 2, 12)
    assert _wrong(larger, balance=balance, rows=8) == 0


def test_the_model_breaks_a_program_that_runs_off_the_end() -> None:
    """Positive control: the old constant program printed and ran off the end."""
    program = "-1 0 0 5 -1 48"
    assert _output(program, "0", zero=False) == "0"
    assert _output(program, "0", zero=True) != "0"
