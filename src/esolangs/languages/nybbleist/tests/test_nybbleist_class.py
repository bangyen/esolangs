"""Two-counter machines in Nybbleist: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.nybbleist.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose queue is ``1^a 2 1^b`` between states."""

    def label(state: int, part: int = 0) -> str:
        return f"{state:03X}{part}"

    code = ["*1" * start[0], "*2", "*1" * start[1], "#", label(0)]

    def turn(state: int, go: int) -> None:
        """Move all that lies before the 4 behind it."""
        loop, one, two = (label(state, part) for part in (1, 2, 3))
        code.append(f":{loop}<X~X{one}~X{two}#{label(go)}")
        code.append(f":{one}*1#{loop}:{two}*2#{loop}")

    for state, (op, arg, *to) in enumerate(machine):
        code.append(f":{label(state)}")
        if op == "out":
            code.append(f"!3{arg}#{label(to[0])}")
        elif op == "inc" and arg:
            code.append(f"*1#{label(to[0])}")
        elif op == "inc":
            code.append("*4*1")
            turn(state, to[0])
        else:
            # What comes off is a 1, or the 2.
            code.append(f"{'>' if arg else '<'}X~X{label(to[0])}")
            if arg:
                code.append(f"*2#{label(to[1])}")
            else:
                code.append("*4*2")
                turn(state, to[1])
    code.append(f":{label(len(machine))}@")
    return "".join(code)


#: Called with Y = 0 it pushes X on its deque, and with Y = 1 it pops into X, or
#: leaves X = 2 if the deque is empty.  ``|`` gets back the deque it last had.
_OTHER, _BLOCK = "FFFFF", "[|~Y1*X#2:1%2>X:2]FFFFF"


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: stack 0 is the back of the deque, stack 1 that of a block.

    The old one pushed on the front by turning the whole queue past.
    """
    machine = as_stacks(machine, start)

    def label(state: int) -> str:
        return f"{state:04X}"

    def other(task: int, bit: int) -> str:
        return f"^XX+X{bit}^YY+Y{task}#{_OTHER}"

    code = [f"#{label(0)}"]
    for state, (op, arg, *to) in enumerate(machine):
        code.append(f":{label(state)}")
        if op == "out":
            code.append(f"!3{arg}#{label(to[0])}")
        elif op == "push":
            code.append(f"*{to[1]}" if arg == 0 else other(0, to[1]))
            code.append(f"#{label(to[0])}")
        else:
            code.append(f"%{label(to[2])}>X" if arg == 0 else other(1, 2))
            # X is 1, 0 or 2, for the bit or the bottom.
            code.append(f"~X{label(to[0])}~X{label(to[2])}#{label(to[1])}")
    return "".join([*code, f":{label(len(machine))}@", _BLOCK])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Nybbleist", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run)


def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Nybbleist")
    assert second == 2 * first
