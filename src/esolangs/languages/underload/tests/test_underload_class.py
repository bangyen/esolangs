"""Two-counter machines in Underload: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.underload.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps

#: The empty stack, and code that pushes a 0 or a 1.  A stack run over three programs,
#: for the bottom, a 0 and a 1, runs its own over the rest of the stack.
_EMPTY, _PUSH = "!!^", ("a(!~!)~*(~^)*", "a(~!~!)~*(~^)*")
#: From ``b a m`` to ``w b``, where ``w`` pushes ``a m``.
_TUCK = "~a~a*~"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the stack is ``b a i m`` when ``m`` starts state i."""
    machine = as_stacks(machine, start)
    size = len(machine) + 1

    def jump(state: int) -> str:
        """Run state ``state`` from ``b a m``."""
        return f"({'!' * (size - 1 - state)}{'~!' * state}^)~:^"

    parts = []
    for op, arg, *to in machine:
        if op == "out":
            parts.append(f"({arg})S{jump(to[0])}")
        elif op == "push":
            around = ("~", "~") if arg == 0 else (_TUCK, "~^")
            parts.append(f"{around[0]}{_PUSH[to[1]]}{around[1]}{jump(to[0])}")
        else:
            before, after = ("~", "~") if arg == 0 else (_TUCK, "~^")
            empty = f"({_EMPTY}){after}{jump(to[2])}"
            one, nought = (f"{after}{jump(state)}" for state in to[:2])
            parts.append(f"{before}({empty})~({nought})~({one})~^")
    # Halting drops the stack.
    table = "".join(f"({part})" for part in [*parts, "!!!"])
    master = f"~({table})~*^"
    return f"({_EMPTY})({_EMPTY})({master}){jump(0)}"


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Underload", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Underload")
    assert second == 2 * first
