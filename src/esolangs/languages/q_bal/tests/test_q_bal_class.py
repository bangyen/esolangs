"""Two-counter machines in Q-BAL: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.q_bal.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: four lines a state, after four of setup."""
    lines = ["Q a", f"{start[0]} -> a", "Q b", f"{start[1]} -> b"]

    def jump(state: int) -> str:
        # The line's end adds 1.
        return f"; = {{{4 * state + 4}}}"

    for op, arg, *to in machine:
        counter = "ab"[arg]
        if op == "out":
            code = [f"{arg} -> out", jump(to[0])]
        elif op == "inc":
            code = [f"{counter} + 1 -> {counter}", jump(to[0])]
        else:
            # The first line skips the second on a positive counter.
            code = [f"; + (*{counter} != 0) -> ;", jump(to[1])]
            code += [f"{counter} - 1 -> {counter}", jump(to[0])]
        lines += code + ["1 ->"] * (4 - len(code))
    return "\n".join(lines)


def _run(code: str) -> str:
    return native_runner(run)(code).replace("\n", "")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Q-BAL", compile_machine)
