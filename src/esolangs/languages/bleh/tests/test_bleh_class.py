"""Two-counter machines in Bleh: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.bleh.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return one function a state; counter ``v`` is the bitstring ``1^v``."""
    a, b = ("1" * value or "[]" for value in start)
    lines = ["^: std::io;", f"main : = s0({a}, {b});"]
    for state, (op, arg, *to) in enumerate(machine):
        if op == "inc":
            grown = ("[1, a], b", "a, [1, b]")[arg]
            body = f"a, b = s{to[0]}({grown})"
        elif op == "dec":
            some = ("[_, a..], b", "a, [_, b..]")[arg]
            none = ("[], b", "a, []")[arg]
            body = f"{some} = s{to[0]}(a, b) : {none} = s{to[1]}({none})"
        elif op == "push":
            grown = (f"[{to[1]}, a], b", f"a, [{to[1]}, b]")[arg]
            body = f"a, b = s{to[0]}({grown})"
        elif op == "pop":
            some = ("[{}, a..], b", "a, [{}, b..]")[arg]
            none = ("[], b", "a, []")[arg]
            body = (
                f"{some.format(1)} = s{to[0]}(a, b)"
                f" : {some.format(0)} = s{to[1]}(a, b) : {none} = s{to[2]}({none})"
            )
        else:
            body = f"a, b = {{io::debug {arg}; s{to[0]}(a, b)}}"
        lines.append(f"s{state} : {body};")
    lines.append(f"s{len(machine)} : _, _ = [];")
    return "\n".join(lines)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bleh", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, native_runner(run))


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Bleh")
    assert second == 2 * first
