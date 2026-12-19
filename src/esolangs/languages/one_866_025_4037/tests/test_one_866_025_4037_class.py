"""Two-counter machines in 1-866-025-4037: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.one_866_025_4037.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.lambda_machine import combinators, lower, spell

#: The page's B, C, I, K and W.
_B, _C, _I, _K, _W = "``rqr", "``rrr", "`kk", "``rkr", "``r``qr`o`kkr"
#: ``S = B (B W) (B B C)``.
_S = f"``{_B}`{_B}{_W}``{_B}{_B}{_C}"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a digit prints itself and returns its argument."""
    names = {"K": _K, "S": _S, "I": _I, "0": "0", "1": "1"}
    term = lower(machine, start, "I", lambda digit, go: [digit, go])
    return spell(combinators(term), names, lambda f, x: f"`{f}{x}")


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=100)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("1-866-025-4037", compile_machine)
