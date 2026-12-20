"""Two-counter machines in Bruijndejx: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.bruijndejx.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.lambda_machine import Term, lower
from tests.support.two_stacks import check_stacks

#: Functions that print a bit and go on as their argument.
_PRINTS = {"0": "/", "1": "\\"}


def _spell(term: Term, bound: tuple[str, ...] = ()) -> str:
    """Write a term: a name is the count of binders inside its own."""
    if isinstance(term, str):
        return f" {bound.index(term)}" if term in bound else _PRINTS.get(term, term)
    if isinstance(term, tuple):
        return f"[{_spell(term[1], (term[0], *bound))}]"
    # The function comes after its argument.
    return f"{_spell(term[1], bound)}{_spell(term[0], bound)}."


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``/x`` prints 0 and runs ``x``, ``\\x`` prints 1."""
    return _spell(lower(machine, start, "*", lambda digit, go: [digit, go]))


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bruijndejx", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)
