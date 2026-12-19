"""Two-counter machines as functions: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from math import isqrt

import pytest

from esolangs.languages.algebraic_programming_language.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def _name(state: int) -> str:
    """Return a name in capitals."""
    return "S" + "".join(chr(ord("A") + int(digit)) for digit in str(state))


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, a function of the counters for each state.

    The halting state returns ``1 + (a + b)^2 + a``, which is never 0.
    """
    machine = machine[:-REPORTING]
    lines = [f"{_name(len(machine))}(a, b) = 1 + (a + b) * (a + b) + a"]
    for state, (op, arg, *to) in enumerate(machine):
        sign = "+" if op == "inc" else "-"
        go = f"{_name(to[0])}({f'a {sign} 1, b' if arg == 0 else f'a, b {sign} 1'})"
        if op == "dec":
            go = f"({'ab'[arg]} & {go}) | {_name(to[1])}(a, b)"
        lines.append(f"{_name(state)}(a, b) = {go}")
    return "\n".join([*lines, f"{_name(0)}({start[0]}, {start[1]})"])


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    value = int(native_runner(run)(code.splitlines())) - 1
    both = isqrt(value)
    first = value - both * both
    return "1" * first + "0" + "1" * (both - first)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Algebraic Programming Language", compile_machine)
