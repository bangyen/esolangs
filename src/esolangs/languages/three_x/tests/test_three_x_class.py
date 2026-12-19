"""Two-counter machines in 3x: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.three_x.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.while_program import Words, lower, variables

#: ``x`` makes ``(c - b) / a`` of the top three.
_ZERO, _ONE, _LESS = "333x", "3333x3x", "33333xx"
#: Drop the top, by storing it under the key 3.
_DROP = "3#v"


def _key(v: int) -> str:
    """Return code that pushes ``v``, as 1 more than ``v - 1``."""
    return (_ONE + _LESS) * v + _ZERO + "x" * v


def _set(v: int, code: str) -> str:
    return _key(v) + code + "v"


def _get(v: int) -> str:
    return _key(v) + "^"


_WORDS = Words(
    # Key 3 is the one that takes what is dropped, so the names start at 4.
    inc=lambda v: _set(v + 4, _ONE + _LESS + _get(v + 4) + "x"),
    dec=lambda v: _set(v + 4, _ONE + _ONE + _get(v + 4) + "x"),
    open=lambda v: f"{_get(v + 4)}({_DROP}",
    close=lambda v: f"{_get(v + 4)}){_DROP}",
    write=lambda digit: f"[{digit}]",
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    # An unset variable reads as 3.
    clear = "".join(_set(v + 4, _ZERO) for v in range(variables(machine)))
    return clear + lower(machine, start, _WORDS)


_run = native_runner(run)


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=30)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("3x", compile_machine)
