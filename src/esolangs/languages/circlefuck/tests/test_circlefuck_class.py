"""Two-counter machines in Circlefuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.circlefuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
)
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with its data after the ``@``.

    That is stack 0 with its top last, a fixed number of cells, and stack 1 with its
    top first.  The cells between are a flag for each state, then ``running``, ``empty``
    and ``scratch``.  ``{`` and ``}`` put a cell in and take one out next to them.  A 0
    is a 1, a 1 is a 2, and the bottom is a 3.
    """
    machine = as_stacks(machine, start)
    halt = len(machine)
    running, empty, scratch, end = halt + 1, halt + 2, halt + 3, halt + 4
    code: list[str] = []
    at = end

    def add(cell: int, text: str) -> None:
        nonlocal at
        code.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    def push(stack: int, item: int) -> None:
        nonlocal at
        add(end if stack else 0, "{" + "+" * item)
        # Before the first cell between, the new one is to its left.
        at = end if stack else -1

    # The tape is a ring: go back from the program's start to its last cell.
    code.append("<")
    add(0, "+")
    add(running, "+[")
    for state, (op, arg, *to) in enumerate(machine):
        add(state, "[-")
        if op == "out":
            add(scratch, "+" * (48 + arg) + ".[-]")
            add(to[0], "+")
        elif op == "push":
            push(arg, 1 + to[1])
            add(to[0], "+")
        else:
            one, zero, none = to
            top = end if arg else -1
            add(zero, "+")
            add(top, "-[")
            add(zero, "-")
            add(one, "+")
            add(top, "-[")
            add(one, "-")
            add(none, "+")
            add(empty, "+")
            add(top, "-]]}")
            # The next cell comes to where the pointer is.
            at = end if arg else 0
            add(empty, "[-")
            push(arg, 3)
            add(empty, "]")
        add(state, "]")
    add(halt, "[-")
    add(running, "-")
    add(halt, "]")
    add(running, "]@")
    return "".join(code) + r"\3" + r"\0" * end + r"\3"


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_machines_agree_at_a_constant_cost() -> None:
    check_compiler(compile_machine, _run)
    check_stacks(compile_machine, _run)
    # A step costs the same on a higher stack.
    first, second = extra_steps(compile_machine, "Circlefuck")
    assert second == 2 * first
