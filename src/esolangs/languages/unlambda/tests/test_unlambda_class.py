"""Two-counter machines in Unlambda: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.unlambda.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_endless,
    check_short,
)
from tests.support.lambda_machine import combinators, lower, spell
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, where a counter passes through a digit's print."""
    names = {"K": "k", "S": "s", "I": "i", "0": ".0", "1": ".1"}
    term = combinators(lower(machine, start, "I"), strict=True)
    return spell(term, names, lambda f, x: f"`{f}{x}")


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=30)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Unlambda", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run, count=10, long=8)


@pytest.mark.slow
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Unlambda")
    assert second == 2 * first
