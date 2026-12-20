"""Two-counter machines in Underload: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.underload.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, has_stacks

#: The counter 0, and code that adds 1.  A counter run over two programs drops
#: the top one and runs the other if it is 0; else it runs the top one over
#: the counter less 1.
_ZERO, _ADD = "!^", "a(~!)~*(~^)*"
#: The same for a stack, over the programs for the bottom, a 0 and a 1.
_EMPTY, _PUSH = "!!^", ("a(!~!)~*(~^)*", "a(~!~!)~*(~^)*")
#: From ``b a m`` to ``w b``, where ``w`` pushes ``a m``.
_TUCK = "~a~a*~"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the stack is ``b a i m`` when ``m`` starts state i."""
    size = len(machine) + 1

    def jump(state: int) -> str:
        """Run state ``state`` from ``b a m``."""
        return f"({'!' * (size - 1 - state)}{'~!' * state}^)~:^"

    zero = _EMPTY if has_stacks(machine) else _ZERO

    def number(value: int) -> str:
        return f"({zero})" + _ADD * value

    parts = []
    for op, arg, *to in machine:
        if op == "out":
            parts.append(f"({arg})S{jump(to[0])}")
        elif op in ("inc", "push"):
            around = ("~", "~") if arg == 0 else (_TUCK, "~^")
            add = _ADD if op == "inc" else _PUSH[to[1]]
            parts.append(f"{around[0]}{add}{around[1]}{jump(to[0])}")
        elif op == "pop":
            before, after = ("~", "~") if arg == 0 else (_TUCK, "~^")
            empty = f"({_EMPTY}){after}{jump(to[2])}"
            one, nought = (f"{after}{jump(state)}" for state in to[:2])
            parts.append(f"{before}({empty})~({nought})~({one})~^")
        elif arg == 0:
            empty, rest = f"({_ZERO})~{jump(to[1])}", f"~{jump(to[0])}"
            parts.append(f"~({empty})~({rest})~^")
        else:
            empty, rest = f"({_ZERO})~^{jump(to[1])}", f"~^{jump(to[0])}"
            parts.append(f"{_TUCK}({empty})~({rest})~^")
    # Halting drops the stack.
    table = "".join(f"({part})" for part in [*parts, "!!!"])
    master = f"~({table})~*^"
    return f"{number(start[1])}{number(start[0])}({master}){jump(0)}"


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Underload", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)
