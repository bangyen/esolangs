"""Two-counter machines in Brainfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.brainfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import BRAINFUCK, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return lower(machine, start, BRAINFUCK)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Brainfuck", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def test_a_bit_costs_more_on_a_higher_stack() -> None:
    """Its compiler walks along the tape to the top: docs/proofs/efficiency.md."""
    first, second = extra_steps(compile_machine, "brainfuck")
    assert second > 2.2 * first
