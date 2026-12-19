"""Two-counter machines in Fish: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.fish.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def _number(value: int) -> str:
    """Push a number at least 0."""
    return "0" + "f+" * (value // 15) + f"{value % 15:x}+"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: two rows a state, and the counters on the stack."""

    def jump(state: int) -> str:
        # The first row sets up the stack; the jump leaves two blanks to enter by.
        return f"0{_number(2 * state + 1)}."

    rows = [f"  {_number(start[0])}{_number(start[1])}{jump(0)}"]
    for op, arg, *to in machine:
        swap = "$" if arg == 0 else ""
        if op == "out":
            rows += [f"  {arg}n{jump(to[0])}", ""]
        elif op == "inc":
            rows += [f"  {swap}1+{swap}{jump(to[0])}", ""]
        else:
            # A 0 skips the arrow down.
            test = f"  {swap}:?"
            rows.append(f"{test}v{swap}{jump(to[1])}")
            rows.append(f"{' ' * len(test)}>1-{swap}{jump(to[0])}")
    return "\n".join([*rows, "  ;"])


def _run(code: str) -> str:
    return native_runner(run)(code.splitlines())


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Fish", compile_machine)
