"""Two-counter machines in Nybbleist: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.nybbleist.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks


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
        elif op == "push" and arg:
            code.append(f"*{2 - to[1]}*1#{label(to[0])}")
        elif op == "push":
            code.append(f"*4*1*{2 - to[1]}")
            turn(state, to[0])
        elif op == "pop":
            # A 1 lies outside of each bit, which is a 1 or a 2.
            take = f"{'>' if arg else '<'}X~X"
            code.append(f"{take}{label(state, 4)}")
            if arg:
                code.append(f"*2#{label(to[2])}")
            else:
                code.append("*4*2")
                turn(state, to[2])
            code.append(f":{label(state, 4)}{take}{label(to[0])}#{label(to[1])}")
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


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Nybbleist", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)
