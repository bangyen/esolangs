"""Two-counter machines in Turing Code: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.turing_code.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_steps import lower
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which leaves the counters on the tape."""
    steps = lower(machine[:-REPORTING], start)
    # Cell 0 holds 5, which reads as a 0 but keeps its place in the output.
    lines = ["!!DTM", "set tape [5]", "set state s0"]
    for step, (kind, arg, to) in enumerate(steps):
        if kind == "test":
            rules = f"0,0,Z,s{to}|5,5,Z,s{to}|1,1,Z,s{arg}"
        elif kind == "write":
            rules = f"0,{arg},Z,s{to}|1,{arg},Z,s{to}"
        else:
            way = "R" if arg > 0 else "L"
            rules = "|".join(f"{cell},{cell},{way},s{to}" for cell in (0, 1, 5))
        lines.append(f"s{step}{{{rules}}}")
    return "\n".join(lines)


def _stacks(code: str) -> str:
    """Return the two stacks."""
    cells = [*native_runner(run)(code).strip("[]").split(","), *"0" * 6]
    stacks = ["", ""]
    for which in (0, 1):
        at = 4 + which
        while cells[at] == "1":
            stacks[which] += cells[at + 2]
            at += 4
    return " ".join(stacks)


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    cells = native_runner(run)(code).strip("[]").split(",")
    return "1" * cells[2::2].count("1") + "0" + "1" * cells[3::2].count("1")


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Turing Code", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _stacks, final=lambda a, b: f"{a} {b}")
