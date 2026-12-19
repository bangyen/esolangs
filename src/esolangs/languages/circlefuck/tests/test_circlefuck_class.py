"""Two-counter machines in Circlefuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.circlefuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

#: Each cell has a flag before it, 0, and the tape ends with the flag 1.  ``>``
#: puts two zeros before that flag when it meets it.
_TAPE = bit_tape.BRAINFUCK._replace(right=">[-{{>>+<<]>", left="<<")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with one cell of tape after the ``@``."""
    code = bit_tape.lower(machine, start, _TAPE)
    return rf"<<{code}@\0\0\1"


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Circlefuck", compile_machine)
