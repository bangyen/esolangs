"""Two-counter machines in Bitdeque: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.bitdeque.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose deque is ``1^a 0 1^b`` between states.

    A state starts with a 1 in the register, so that a GOTO jumps.
    """
    machine = machine[:-REPORTING]
    code = ["PUSH", "INVERT", *["INJECT"] * start[0], *["PUSH"] * start[1]]
    begins = []
    at = len(code) + 1
    for op, *_ in machine:
        begins.append(at)
        at += 2 if op == "inc" else 5
    begins.append(at)
    for op, arg, *to in machine:
        add, take = ("INJECT", "EJECT") if arg == 0 else ("PUSH", "POP")
        go, *other = [f"GOTO {begins[target]}" for target in to]
        # A test that finds the 0 puts it back.
        code += [add, go] if op == "inc" else [take, go, add, "INVERT", *other]
    return " ".join(code)


def _run(code: str) -> str:
    return native_runner(run)(code).replace(" ", "").strip()


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bitdeque", compile_machine)
