"""Two-counter machines in Dimensional: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.dimensional.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with three tapes: cells for the states, and the stacks.

    Pointer 3 picks a tape, and each keeps its own pointer 2.  A stack's rests on the
    0 above its top.  A 0 is a 1 and a 1 is a 2, with a 0 below the first.
    """
    machine = as_stacks(machine, start)
    halt = len(machine)
    running, empty, scratch = halt + 1, halt + 2, halt + 3
    code: list[str] = []
    tape = at = 0

    def move(steps: int) -> str:
        return (">0" if steps > 0 else "<0") * abs(steps)

    def use(which: int, text: str) -> None:
        """Go to a tape, with tape 0 left on cell 0, as a loop may be skipped."""
        nonlocal tape
        if which:
            add(0, "")
        if which != tape:
            code.append(f"$3{move(which - tape)}$2")
        code.append(text)
        tape = which

    def add(cell: int, text: str) -> None:
        nonlocal at
        steps, at = cell - at, cell
        use(0, move(steps) + text)

    add(0, "+")
    add(running, "+[")
    for state, (op, arg, *to) in enumerate(machine):
        add(state, "[-")
        if op == "out":
            add(scratch, "+" * (48 + arg) + ".[-]")
            add(to[0], "+")
        elif op == "push":
            use(1 + arg, "+" * (1 + to[1]) + ">0")
            add(to[0], "+")
        else:
            one, zero, none = to
            add(none, "+")
            add(empty, "+")
            use(1 + arg, "<0[-")
            add(none, "-")
            add(empty, "-")
            add(zero, "+")
            use(1 + arg, "[-")
            add(zero, "-")
            add(one, "+")
            use(1 + arg, "]]")
            # On the 0 below the first item, go back up.
            add(empty, "[-")
            use(1 + arg, ">0")
            add(empty, "]")
        add(state, "]")
    add(halt, "[-")
    add(running, "-")
    add(halt, "]")
    add(running, "]")
    return "".join(code)


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_machines_agree_at_a_constant_cost() -> None:
    check_compiler(compile_machine, _run)
    check_stacks(compile_machine, _run)
    # A step costs the same on a higher stack.
    first, second = extra_steps(compile_machine, "Dimensional")
    assert second == 2 * first
