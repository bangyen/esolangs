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
from tests.support.two_stacks import check_stacks, extra_steps, number


def _name(state: int) -> str:
    """Return a name in capitals."""
    return "S" + "".join(chr(ord("A") + int(digit)) for digit in str(state))


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program whose functions have one argument, ``2^a 3^b``."""
    machine = machine[:-REPORTING]
    lines = [f"{_name(len(machine))}(n) = n"]
    for state, (op, arg, *to) in enumerate(machine):
        prime = 2 + arg
        go = f"{_name(to[0])}(n * {prime})"
        if op == "dec":
            go = f"(n % {prime} & {_name(to[1])}(n)) | {_name(to[0])}(n / {prime})"
        lines.append(f"{_name(state)}(n) = {go}")
    return "\n".join([*lines, f"{_name(0)}({2 ** start[0] * 3 ** start[1]})"])


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, a function of the counters for each state.

    The halting state returns ``1 + (a + b)^2 + a``, which is never 0.
    """
    machine = machine[:-REPORTING]
    lines = [f"{_name(len(machine))}(a, b) = 1 + (a + b) * (a + b) + a"]
    for state, (op, arg, *to) in enumerate(machine):
        counter = "ab"[arg]

        def call(to: int, value: str, arg: int = arg) -> str:
            return f"{_name(to)}({f'{value}, b' if arg == 0 else f'a, {value}'})"

        if op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            lines.append(
                f"{_name(state)}(a, b) = {call(to[0], f'2 * {counter} + {1 + to[1]}')}"
            )
            continue
        if op == "pop":
            one = call(to[0], f"({counter} - 2) / 2")
            nought = call(to[1], f"({counter} - 1) / 2")
            some = f"({counter} % 2 & {nought}) | {one}"
            lines.append(
                f"{_name(state)}(a, b) = ({counter} & ({some})) | {_name(to[2])}(a, b)"
            )
            continue
        sign = "+" if op == "inc" else "-"
        go = f"{_name(to[0])}({f'a {sign} 1, b' if arg == 0 else f'a, b {sign} 1'})"
        if op == "dec":
            go = f"({'ab'[arg]} & {go}) | {_name(to[1])}(a, b)"
        lines.append(f"{_name(state)}(a, b) = {go}")
    return "\n".join([*lines, f"{_name(0)}({start[0]}, {start[1]})"])


def _shown(first: int, second: int) -> int:
    """Return what the halting state does."""
    return 1 + (first + second) ** 2 + first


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


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: native_runner(run)(code.splitlines()).strip(),
        final=lambda first, second: str(_shown(number(first), number(second))),
    )


def test_one_argument_is_enough() -> None:
    def shown(code: str) -> str:
        value = int(native_runner(run)(code.splitlines()))
        powers = [0, 0]
        for arg in (0, 1):
            while value % (2 + arg) == 0:
                value //= 2 + arg
                powers[arg] += 1
        assert value == 1
        return "1" * powers[0] + "0" + "1" * powers[1]

    check_compiler(compile_number, shown)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(
        compile_machine, "Algebraic Programming Language", final=True
    )
    assert second == 2 * first
