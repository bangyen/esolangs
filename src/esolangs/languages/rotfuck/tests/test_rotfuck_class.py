"""Two-counter machines in ROTfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.rotfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

#: Every command takes eight steps, so that each character always runs at the same
#: turn of the eight.  Brackets run at turn 0 only, and at turn 0 the others show
#: as few brackets as these do, each pair in order.  A cell has an empty one on
#: its right, where an untaken ``[`` makes the count of steps odd.
_TAPE = bit_tape.Tape(
    right="+-<,..+-",
    left="+-<,..->",
    set="+->,.+,.-",
    clear="+-<,.+,.-",
    open="[->,.+,.-",
    close="]->,.+,.-",
    write=lambda digit: (
        "+->,.+,.-" * (48 + digit) + "+-<,-+,.-" + "+-<,.+,.-" * (48 + digit)
    ),
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as it stands before the first step."""
    return bit_tape.lower(machine, start, _TAPE)


_run = native_runner(run)


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("ROTfuck", compile_machine)
