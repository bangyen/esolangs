"""Two-counter machines in Bruijndejx: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.bruijndejx.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.lambda_machine import EMPTY, Term, apply, lower
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps

#: Functions that print a bit and go on as their argument.
_PRINTS = {"0": "/", "1": "\\"}


def _spell(term: Term, bound: tuple[str, ...] = ()) -> str:
    """Write a term: a name is the count of binders inside its own."""
    if isinstance(term, str):
        if term in bound:
            return f" {bound.index(term)}"
        return _PRINTS.get(term, f" {term} " if term[0].isupper() else term)
    if isinstance(term, tuple):
        return f"[{_spell(term[1], (term[0], *bound))}]"
    # The function comes after its argument.
    return f"{_spell(term[1], bound)}{_spell(term[0], bound)}."


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``/x`` prints 0 and runs ``x``, ``\\x`` prints 1."""
    return _spell(lower(machine, start, "*", lambda digit, go: [digit, go]))


def _name(state: int) -> str:
    """Return a declaration's name, in letters: a digit would be an index."""
    letters = ""
    while True:
        state, digit = divmod(state, 26)
        letters += chr(ord("a") + digit)
        if not state:
            return "S" + letters


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with a declaration for each state, of the stacks ``a``, ``b``.

    A state names the next one.  A name starts with an empty environment, so no
    closure grows from step to step, as one passed to itself would (``lower``).
    """
    machine = as_stacks(machine, start)
    halt = len(machine)

    def go(state: int, first: Term, second: Term) -> Term:
        return apply(_name(state), first, second)

    lines = []
    for state, (op, arg, *to) in enumerate(machine):

        def then(state: int, value: Term, arg: int = arg) -> Term:
            return go(state, value, "b") if arg == 0 else go(state, "a", value)

        body: Term
        if op == "out":
            body = [str(arg), go(to[0], "a", "b")]
        elif op == "push":
            body = then(to[0], ("s", ("t", ("z", ["s" if to[1] else "t", "ab"[arg]]))))
        else:
            some: list[Term] = [("n", then(next_, "n")) for next_ in to[:2]]
            body = apply("ab"[arg], *some, ("n", then(to[2], EMPTY)))
        lines.append(f"{_name(state)} = {_spell(('a', ('b', body)))}")
    lines.append(f"{_name(halt)} = {_spell(('a', ('b', '*')))}")
    return "; ".join([*lines, _spell(go(0, EMPTY, EMPTY))])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bruijndejx", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def test_two_stacks_by_name_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Bruijndejx")
    assert second == 2 * first
