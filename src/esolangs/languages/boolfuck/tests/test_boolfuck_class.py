"""Two-counter machines in Boolfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.boolfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless


def _write(digit: int) -> str:
    """Print the digit's eight bits, lowest first."""
    return "".join("+;+" if 48 + digit >> bit & 1 else ";" for bit in range(8))


_TAPE = Tape(">", "<", "+", "+", "[", "]", _write)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return lower(machine, start, _TAPE)


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Boolfuck", compile_machine)
