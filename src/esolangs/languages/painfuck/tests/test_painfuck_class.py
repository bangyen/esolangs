"""Two-counter machines in Painfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.painfuck.generator import _encode
from esolangs.languages.painfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless


def _write(digit: int) -> str:
    """Print the digit as a number, and zero the cell."""
    return "ps" * digit + "oz"


_TAPE = Tape("rl", "l", "ps", "s", "a", "b", _write)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return _encode(lower(machine, start, _TAPE))


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Painfuck", compile_machine)
