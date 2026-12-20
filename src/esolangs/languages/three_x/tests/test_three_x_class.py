"""Two-counter machines in 3x: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.three_x.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import Machine, check_compiler
from tests.support.two_stacks import check_stacks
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


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program on a tape of bits."""
    return _set(4, f"{_ONE}{_LESS}{_key(4)}x") + bit_tape.lower(machine, start, _TAPE)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    # An unset variable reads as 3.
    clear = "".join(_set(v + 4, _ZERO) for v in range(variables(machine)))
    return clear + lower(machine, start, _WORDS)


_run = native_runner(run)


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=30)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run, count=10, long=8)
