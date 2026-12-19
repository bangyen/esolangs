"""Two-counter machines in Dimensional: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.dimensional.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import BRAINFUCK, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless

_TAPE = BRAINFUCK._replace(right=">0", left="<0")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return lower(machine, start, _TAPE)


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Dimensional", compile_machine)
