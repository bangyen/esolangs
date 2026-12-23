"""Two-counter machines in Stisp: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.stisp.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a counter is a list of 1s, and the head is the state."""
    machine = machine[:-REPORTING]
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        more = ("(1 . a), b", "a, (1 . b)")[arg]
        if op == "inc":
            rules.append(f"Q{state} -> s[a, b] = Q{to[0]} -> s[{more}];")
        elif op == "push":
            more = (f"({to[1]} . a), b", f"a, ({to[1]} . b)")[arg]
            rules.append(f"Q{state} -> s[a, b] = Q{to[0]} -> s[{more}];")
        elif op == "pop":
            for bit in (1, 0):
                more = (f"({bit} . a), b", f"a, ({bit} . b)")[arg]
                rules.append(f"Q{state} -> s[{more}] = Q{to[1 - bit]} -> s[a, b];")
            empty = ("(), b", "a, ()")[arg]
            rules.append(f"Q{state} -> s[{empty}] = Q{to[2]} -> s[{empty}];")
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


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        _run,
        final=lambda first, second: f"{first[::-1]}0{second[::-1]}",
    )


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Stisp", final=True)
    assert second == 2 * first
