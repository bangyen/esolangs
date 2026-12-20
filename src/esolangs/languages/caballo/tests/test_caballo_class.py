"""Two-counter machines in Caballo: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.caballo.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)

#: Keep a stack whose top is 0, and cancel any other.
_ZERO = "(1+di-)"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the stack is the state, then the counters."""
    machine = machine[:-REPORTING]
    states = "0"
    for op, arg, *to in reversed(machine):
        swap = str(2 + arg)
        go, *other = ["i" * target for target in to]
        if op == "inc":
            code = f"{swap}i{swap}{go}"
        else:
            code = f"{swap}(d{swap}{go}+{_ZERO}{swap}{other[0]})"
        states = f"({_ZERO}{code}+d{states})"
    setup = "i" * start[1] + "q" + "i" * start[0] + "q"
    # The loop adds up every stack on the way; only the last has the top state.
    return f"{setup}[{states}]{'d' * len(machine)}p"


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    text = native_runner(run)(code).strip("[]")
    first, second, *_ = [*(int(part) for part in text.split(",") if part), 0, 0]
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Caballo", compile_machine)
