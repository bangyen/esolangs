"""Two-counter machines in Bitdeque: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.bitdeque.interpreter import run
from esolangs.languages.bitdeque.tests import deque_of
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose deque is ``1^a 0 1^b`` between states.

    A state starts with a 1 in the register, so that a GOTO jumps.  A stack has a 1
    outside of each of its bits.
    """
    machine = machine[:-REPORTING]
    code = ["PUSH", "INVERT", *["INJECT"] * start[0], *["PUSH"] * start[1]]
    begins = []
    at = len(code) + 1
    sizes = {"inc": 2, "dec": 5, "push": 5, "pop": 9}
    for op, *_ in machine:
        begins.append(at)
        at += sizes[op]
    begins.append(at)
    for state, (op, arg, *to) in enumerate(machine):
        add, take = ("INJECT", "EJECT") if arg == 0 else ("PUSH", "POP")
        if op == "push":
            turn = [] if to[1] else ["INVERT"]
            go = f"GOTO {begins[to[0]]}"
            code += [*turn, add, *turn, add, go, *[go] * (2 - 2 * len(turn))]
            continue
        go, *other = [f"GOTO {begins[target]}" for target in to]
        if op == "pop":
            some = f"GOTO {begins[state] + 5}"
            code += [take, some, add, "INVERT", other[1], take, go, "INVERT", other[0]]
            continue
        # A test that finds the 0 puts it back.
        code += [add, go] if op == "inc" else [take, go, add, "INVERT", *other]
    return " ".join(code)


def _run(code: str) -> str:
    return deque_of(native_runner(run)(code)).replace(" ", "")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bitdeque", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        _run,
        final=lambda first, second: (
            "".join(f"1{bit}" for bit in reversed(first))
            + "0"
            + "".join(f"{bit}1" for bit in second)
        ),
    )


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Bitdeque", final=True)
    assert second == 2 * first
