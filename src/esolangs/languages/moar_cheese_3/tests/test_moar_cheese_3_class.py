"""Two-counter machines in moar cheese :3: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.moar_cheese_3.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)

#: Names for the states; ``0``, ``1`` and ``2`` are the queue's.
_NAMES = [chr(code) for code in range(33, 127) if chr(code) not in "()012"]
#: Move a 1 to the back and go on to the next byte.
_MOVE = "1((1) ())"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose queue is ``1^a 0 1^b 2`` between states."""
    machine = machine[:-REPORTING]
    code = []
    for name, (op, arg, *to) in zip(_NAMES, machine, strict=False):
        go, *other = [f"2((2) {_NAMES[target]})" for target in to]
        if op == "inc" and arg == 0:
            body = f"{_MOVE} 0((1) (0) ()) {go} ()"
        elif op == "inc":
            body = f"{_MOVE} 0((0) ()) 2((1) (2) {_NAMES[to[0]]}) ()"
        else:
            # The first byte of the counter picks what the 2 will do.
            first = f"1({_MOVE} {go} ()) {other[0]}"
            if arg == 0:
                body = f"{first} 0({_MOVE} (0) ()) ()"
                body = body.replace(f"{go} ()", f"0((0) ()) {go} ()")
            else:
                body = f"{_MOVE} 0({first} (0) ()) ()"
        code.append(f"{name}({body})")
    queue = ["(1)"] * start[0] + ["(0)"] + ["(1)"] * start[1] + ["(2)"]
    return " ".join([*code, *queue, _NAMES[0]])


def _run(code: str) -> str:
    return native_runner(run)(code).removesuffix("2")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("moar cheese :3", compile_machine)
