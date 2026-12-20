"""Two-counter machines in Lorry: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.lorry.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import while_program
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def _go(variable: int, extra: int, code: str) -> str:
    """Drive to a depot with ``extra`` fuel left, run ``code`` and drive back."""
    trip = variable + 1
    return "-" * (2 * trip + extra) + ">" * trip + code + "<" * trip


def _take(variable: int) -> str:
    """Take 1 off a variable; the tank is then 1, or 0 if there was none."""
    return _go(variable, 0, "-")


def _add(variable: int) -> str:
    return _go(variable, 1, "+")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which ends with the counters in depots 1 and 2.

    Between commands the lorry is at depot 0 with no fuel.
    """
    words = while_program.Words(
        inc=_add,
        # Leave the fuel at depot 0.
        dec=lambda v: _take(v) + "+",
        open=lambda v: _take(v) + "[" + _add(v),
        close=lambda v: _take(v) + "]",
        write=str,
    )
    return while_program.lower(machine[:-REPORTING], start, words)


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    first, second, *_ = map(int, native_runner(run)(code).split())
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Lorry", compile_machine)
