"""Two-counter machines in Eval: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.eval.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a string for each state, then the counters, in a row.

    The left stack holds the row up to the place in use, and the right one the rest.
    A state's string runs with itself on top of the left stack.
    """
    count = len(machine) + 1

    def go(here: int, to: int) -> str:
        return "=" * (here - to) if to < here else "~=~" * (to - here)

    codes = []
    for state, (op, arg, *to) in enumerate(machine):
        at = count + arg
        if op == "out":
            code = f"0{'+' * arg}.{go(state, to[0])}"
        elif op == "inc":
            code = f"{go(state, at)}+{go(at, to[0])}"
        else:
            # Each inner string leaves a 0 for the other, or for the ``;``.  A
            # backquote in a string is a quote.
            code = f"{go(state, at)}^=`-{go(at, to[0])}0`~=~?!=`{go(at, to[1])}0`~=~?!;"
        codes.append(f'"{code}^!"')
    counters = ["0" + "+" * value for value in start]
    return "".join([*codes, '""', *counters, go(count + 1, 0), "^!"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Eval", compile_machine)
