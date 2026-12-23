"""Two-counter machines in Subleq: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.subleq.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support import subtract_machine
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    check_two_numbers,
)
from tests.support.two_stacks import check_stacks, extra_steps, has_stacks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: each state takes nine cells, and the data follow."""
    if has_stacks(machine):
        return subtract_machine.lower(
            machine, lambda take, off, to: (take, off, to), lambda cell: (cell, -1)
        )
    size = 9 * len(machine)
    # The counters, 0, 1, -1, and the two digits.
    first, zero, one, less, digits = size, size + 2, size + 3, size + 4, size + 5

    def jump(state: int) -> list[int]:
        return [zero, zero, -1 if state == len(machine) else 9 * state]

    cells: list[int] = []
    for state, (op, arg, *to) in enumerate(machine):
        here = 9 * state
        if op == "out":
            code = [digits + arg, -1, 0]
        elif op == "inc":
            code = [less, first + arg, here + 3]
        else:
            # Taking 0 off a counter jumps if it is 0.
            empty = jump(to[1])[2]
            code = [zero, first + arg, empty, one, first + arg, here + 6]
        code += jump(to[0])
        cells += code + [0] * (9 - len(code))
    return " ".join(map(str, [*cells, *start, 0, 1, -1, 48, 49]))


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Subleq", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def _load(code: str) -> _Machine:
    return _Machine(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    check_two_numbers(compile_machine, _load, count=4)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Subleq")
    assert second == 2 * first
