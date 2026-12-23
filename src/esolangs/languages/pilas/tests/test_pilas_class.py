"""Two-counter machines in Pilas: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.pilas.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose lines keep in step.

    The first stack is counter 0 and the state, the second counter 1.
    """
    lines = ["", ""]

    def both(top: str = "", bottom: str = "") -> None:
        width = max(len(top), len(bottom))
        lines[0] += top.ljust(width)
        lines[1] += bottom.ljust(width)

    def on(stack: int, code: str) -> None:
        both(*((code, "") if stack == 0 else ("", code)))

    def add(value: int) -> str:
        sign = "+" if value > 0 else "-"
        nines, rest = divmod(abs(value), 9)
        return f"9{sign}" * nines + (f"{rest}{sign}" if rest else "")

    def begin(stack: int) -> None:
        """Run what follows, up to ``close``, if the top of a stack is 0."""
        on(stack, ":~")
        both("{", "{")

    def close() -> None:
        both("1", "1")
        both("}", "}")

    both(f"0{add(start[0])}0", f"0{add(start[1])}")
    both("0", "0")
    both("{", "{")
    for state, (op, arg, *to) in enumerate(machine):
        on(0, ":" + add(-state) if state else ":")
        begin(0)
        go, *other = to
        if op == "out":
            on(0, f"0{add(48 + arg)}." + add(go - state))
        elif op == "push":
            # A 1 for a 1 and a 2 for a 0, over the 0 at the bottom.
            if arg == 0:
                on(0, "~")
            on(1 - arg, add(go - state))
            on(arg, str(2 - to[1]))
            if arg == 0:
                on(1, "~")
        elif op == "pop":
            if arg == 0:
                on(0, "~")
            on(1 - arg, add(to[2] - state))
            for symbol, then in ((1, to[0]), (2, to[1])):
                on(arg, f":{symbol}-")
                begin(arg)
                # Drop it once the tests are over.
                on(arg, f"{3 - symbol}+")
                on(1 - arg, add(then - to[2]))
                close()
            on(arg, ":3-")
            begin(arg)
            on(arg, "+3-")
            close()
            if arg == 0:
                on(1, "~")
        else:
            # The state waits on the other counter's stack.
            if arg == 0:
                on(0, "~")
            on(1 - arg, add(go - state))
            on(arg, "1+" if op == "inc" else "1-")
            if op == "dec":
                on(arg, ":1+")
                begin(arg)
                on(arg, "1+")
                on(1 - arg, add(other[0] - go))
                close()
            if arg == 0:
                on(1, "~")
        close()
    # Go on unless this is the halting state.
    both(":" + add(-len(machine)), "0")
    begin(0)
    on(1, "1+")
    close()
    on(1, ":~")
    both("}", "}")
    return "\n".join(lines)


_run = native_runner(run)


def _run_low(code: str) -> str:
    """Return the output, having checked the heights of the stacks."""
    machine = _Machine(code, ScriptedIO(""))
    while not machine.halted:
        machine.step()
        first, second = machine.state.stks
        assert len(first) <= 4
        assert len(second) <= 3
    return _run(code)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run_low)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Pilas", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Pilas")
    assert second == 2 * first
