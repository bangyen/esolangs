"""Two-counter machines in Kiss: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.kiss.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.lambda_machine import combinators, lower, spell


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``K x`` prints 0 and runs ``x``, ``S x`` prints 1."""
    names = {"K": "K", "S": "S", "I": "(SKK)", "0": "K", "1": "S"}
    term = lower(machine, start, "K", lambda digit, go: [digit, go])
    return spell(
        combinators(term), names, lambda f, x: f"{f}({x})" if len(x) > 1 else f + x
    )


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Kiss", compile_machine)
