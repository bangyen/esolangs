"""Two-counter machines in Fish: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.fish.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
    prime_counters,
)
from tests.support.two_stacks import check_stacks, extra_steps, has_stacks


def _number(value: int) -> str:
    """Push a number at least 0."""
    return "0" + "f+" * (value // 15) + f"{value % 15:x}+"


def _jump(state: int) -> str:
    # The first row sets up the stack; the jump leaves two blanks to enter by.
    return f"0{_number(3 * state + 1)}."


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: three rows a state, and the counters on the stack.

    Two stacks are its two ends, with a 0 between them, a 1 for a 1 and a 2 for a 0.
    """

    setup = "0" if has_stacks(machine) else _number(start[0]) + _number(start[1])
    rows = [f"  {setup}{_jump(0)}"]
    for op, arg, *to in machine:
        swap = "$" if arg == 0 else ""
        if op == "out":
            rows += [f"  {arg}n{_jump(to[0])}", "", ""]
        elif op == "push":
            # ``{`` and ``}`` turn the stack.
            back = "}" if arg else ""
            rows += [f"  {2 - to[1]}{back}{_jump(to[0])}", "", ""]
        elif op == "pop":
            test = f"  {'{' if arg else ''}:?"
            rows.append(f"{test}v{'}' if arg else ''}{_jump(to[2])}")
            rows.append(f"{' ' * len(test)}>1-?v{_jump(to[0])}")
            rows.append(f"{' ' * len(test)}    >{_jump(to[1])}")
        elif op == "inc":
            rows += [f"  {swap}1+{swap}{_jump(to[0])}", "", ""]
        else:
            # A 0 skips the arrow down.
            test = f"  {swap}:?"
            rows.append(f"{test}v{swap}{_jump(to[1])}")
            rows.append(f"{' ' * len(test)}>1-{swap}{_jump(to[0])}")
            rows.append("")
    return "\n".join([*rows, "  ;"])


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with the counters in ``n = 3^x 5^y``, alone on the stack.

    ``,`` gives a float, so ``n / p`` is ``n^2 % (p n - 1)``: for ``n = p m`` that is
    ``p^2 m^2`` mod ``p^2 m - 1``, and ``p^2 m`` is 1 there.
    """
    machine = machine[:-REPORTING]
    rows = [f"  1{'3*' * start[0]}{'5*' * start[1]}{_jump(0)}"]
    for op, arg, *to in machine:
        prime = 3 + 2 * arg
        if op == "inc":
            rows += [f"  {prime}*{_jump(to[0])}", "", ""]
            continue
        test = f"  :{prime}%?"
        rows.append(f"{test}v::*${prime}*1-%{_jump(to[0])}")
        rows += [f"{' ' * len(test)}>{_jump(to[1])}", ""]
    return "\n".join([*rows, "  n;"])


def _run(code: str) -> str:
    return native_runner(run)(code.splitlines())


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Fish", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def _run_number(code: str) -> str:
    """Return the counters, having checked the height of the stack."""
    machine = _Machine(code.splitlines(), ScriptedIO(""))
    while not machine.halted:
        machine.step()
        assert len(machine.stack) <= 4
    return prime_counters(int(_run(code)))


def test_one_number_is_enough() -> None:
    check_compiler(compile_number, _run_number)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Fish")
    assert second == 2 * first
