"""Machines with two stacks in 3x: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.three_x.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import as_stacks, check_stacks, extra_steps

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


def _less(code: str, taken: str) -> str:
    return f"{_ONE}{taken}{code}x"


def _if(test: str, body: str) -> str:
    """Run ``body`` once if ``test`` pushes anything but 0."""
    return f"{test}({_DROP}{body}{_ZERO}){_DROP}"


def compile_numbers(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with the counters under the keys 5 and 6.

    The state is under 4, from 1 with 0 for the halt, and a flag under 7.
    """
    state, flag, size = 4, 7, len(machine)

    def go(to: int) -> str:
        return _set(state, _key((to + 1) % (size + 1)))

    code = go(0) + _set(5, _key(start[0])) + _set(6, _key(start[1]))
    code += f"{_get(state)}({_DROP}"
    for nth, (op, arg, *to) in enumerate(machine):
        cell = 5 + arg
        if op == "out":
            body = f"[{arg}]" + go(to[0])
        elif op == "inc":
            body = _set(cell, _less(_get(cell), _LESS)) + go(to[0])
        else:
            fewer = _set(cell, _less(_get(cell), _ONE)) + go(to[0])
            body = go(to[1]) + _if(_get(cell), fewer)
        code += _set(flag, _ONE)
        code += _if(_less(_get(state), _key(nth + 1)), _set(flag, _ZERO))
        code += _if(_get(flag), body)
    return code + f"{_get(state)}){_DROP}"


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with the key of stack ``s``'s top under ``5 + s``.

    Stack 0 counts up from 10 and stack 1 down from 0, so no key is used twice.
    The state is under 4 and a flag under 7, as in ``compile_numbers``.
    """
    machine = as_stacks(machine, start)
    state, flag, size = 4, 7, len(machine)

    def go(to: int) -> str:
        return _set(state, _key((to + 1) % (size + 1)))

    code = go(0) + _set(5, _key(10)) + _set(6, _ZERO)
    code += f"{_get(state)}({_DROP}"
    for nth, (op, arg, *to) in enumerate(machine):
        cell = 5 + arg
        # _less takes off what these push: -1 and 1.
        grow, shrink = (_LESS, _ONE) if arg == 0 else (_ONE, _LESS)
        if op == "out":
            body = f"[{arg}]" + go(to[0])
        elif op == "push":
            body = _set(cell, _less(_get(cell), grow))
            body += _get(cell) + (_ONE if to[1] else _ZERO) + "v" + go(to[0])
        else:
            depth = _less(_get(cell), _key(10)) if arg == 0 else _get(cell)
            taken = go(to[1]) + _if(_get(cell) + "^", go(to[0]))
            taken += _set(cell, _less(_get(cell), shrink))
            body = go(to[2]) + _if(depth, taken)
        code += _set(flag, _ONE)
        code += _if(_less(_get(state), _key(nth + 1)), _set(flag, _ZERO))
        code += _if(_get(flag), body)
    return code + f"{_get(state)}){_DROP}"


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, native_runner(run), count=10, long=8)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "3x")
    assert second == 2 * first


@pytest.mark.medium
def test_two_numbers_are_enough() -> None:
    check_compiler(compile_numbers, native_runner(run), count=60)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("3x", compile_numbers)
