"""Two-counter machines in Q-BAL: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.q_bal.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with one variable, ``2^a 3^b``: six lines a state."""
    lines = ["Q n", f"{2 ** start[0] * 3 ** start[1]} -> n"]

    def jump(state: int, line: int = 0) -> str:
        return f"; = {{{6 * state + 2 + line}}}"

    for state, (op, arg, *to) in enumerate(machine):
        prime = 2 + arg
        if op == "out":
            code = [f"{arg} -> out", jump(to[0])]
        elif op == "inc":
            code = [f"{prime} \\ n -> n", jump(to[0])]
        else:
            # The first line skips as many as the remainder.
            code = [f"; + (*n | {prime}) -> ;", jump(state, 4), *[jump(to[1])] * 2]
            code += [f"n / {prime} -> n", jump(to[0])]
        lines += code + ["1 ->"] * (6 - len(code))
    return "\n".join(lines)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: nine lines a state, after four of setup."""
    lines = ["Q a", f"{start[0]} -> a", "Q b", f"{start[1]} -> b"]

    def jump(state: int) -> str:
        # The line's end adds 1.
        return f"; = {{{9 * state + 4}}}"

    for state, (op, arg, *to) in enumerate(machine):
        counter = "ab"[arg]
        if op == "out":
            code = [f"{arg} -> out", jump(to[0])]
        elif op == "inc":
            code = [f"{counter} + 1 -> {counter}", jump(to[0])]
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            code = [f"2 \\ {counter} + {1 + to[1]} -> {counter}", jump(to[0])]
        elif op == "pop":
            halve = f"{counter} / 2 -> {counter}"
            code = [f"; + (*{counter} != 0) -> ;", jump(to[2])]
            code += [f"{counter} - 1 -> {counter}", f"; + (*{counter} | 2) -> ;"]
            code += [f"; = {{{9 * state + 4 + 7}}}", halve, jump(to[0])]
            code += [halve, jump(to[1])]
        else:
            # The first line skips the second on a positive counter.
            code = [f"; + (*{counter} != 0) -> ;", jump(to[1])]
            code += [f"{counter} - 1 -> {counter}", jump(to[0])]
        lines += code + ["1 ->"] * (9 - len(code))
    return "\n".join(lines)


def _run(code: str) -> str:
    return native_runner(run)(code).replace("\n", "")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Q-BAL", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def test_one_variable_is_enough() -> None:
    check_compiler(compile_number, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Q-BAL")
    assert second == 2 * first
