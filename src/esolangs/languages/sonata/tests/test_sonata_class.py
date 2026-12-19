"""Two-counter machines in Sonata: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.sonata.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose string is ``i|1^a|1^b`` in state i."""
    # The input is empty, and the first rule replaces it.
    rules = [f"->0|{'1' * start[0]}|{'1' * start[1]}"]
    for state, (op, arg, *to) in enumerate(machine[:-REPORTING]):
        more = ("1_a|_b", "_a|1_b")[arg]
        if op == "inc":
            rules.append(f"{state}|_a|_b->{to[0]}|{more}")
        else:
            empty = ("|_b", "_a|")[arg]
            rules.append(f"{state}|{more}->{to[0]}|_a|_b")
            rules.append(f"{state}|{empty}->{to[1]}|{empty}")
    return "\n".join(rules)


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    _, first, second = native_runner(run)(code).split("|")
    return f"{first}0{second}"


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Sonata", compile_machine)
