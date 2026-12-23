"""Machines with two stacks in 3x: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.three_x.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks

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


#: The tape is under the keys from 5 on, and the head's place under 4.  A 1 is a 4,
#: and a 0 a 3, as that is what an unset key has.
_BIT = f"{_ONE}3{_get(4)}^x"
_TAPE = bit_tape.Tape(
    right=_set(4, _ONE + _LESS + _get(4) + "x"),
    left=_set(4, _ONE + _ONE + _get(4) + "x"),
    set=f"{_get(4)}{_ONE}{_LESS}3xv",
    clear=f"{_get(4)}3v",
    open=f"{_BIT}({_DROP}",
    close=f"{_BIT}){_DROP}",
    write=lambda digit: f"[{digit}]",
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program on a tape of bits."""
    return _set(4, f"{_ONE}{_LESS}{_key(4)}x") + bit_tape.lower(machine, start, _TAPE)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, native_runner(run), count=10, long=8)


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


@pytest.mark.medium
def test_two_numbers_are_enough() -> None:
    check_compiler(compile_numbers, native_runner(run), count=60)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("3x", compile_numbers)
