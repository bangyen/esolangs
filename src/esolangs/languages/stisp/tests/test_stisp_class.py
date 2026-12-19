"""Two-counter machines in Stisp: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.stisp.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a counter is a list of 1s, and the head is the state."""
    machine = machine[:-REPORTING]
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        more = ("(1 . a), b", "a, (1 . b)")[arg]
        if op == "inc":
            rules.append(f"Q{state} -> s[a, b] = Q{to[0]} -> s[{more}];")
        else:
            empty = ("(), b", "a, ()")[arg]
            rules.append(f"Q{state} -> s[{more}] = Q{to[0]} -> s[a, b];")
            rules.append(f"Q{state} -> s[{empty}] = Q{to[1]} -> s[{empty}];")
    rules.append(f"Q{len(machine)} -> s[a, b] = (a 0 b);")
    first, second = ["(" + " ".join("1" * value) + ")" for value in start]
    return "\n".join([*rules, f"Q0 -> s[{first}, {second}]"])


def _run(code: str) -> str:
    """Return the counters, printed as ``((1 1) 0 (1))``."""
    return "".join(char for char in native_runner(run)(code) if char in "01")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Stisp", compile_machine)
