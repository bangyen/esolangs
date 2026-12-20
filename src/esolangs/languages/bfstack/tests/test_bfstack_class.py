"""BFStack runs one-stack machines and no more: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random
from functools import partial

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.bfstack.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.gate_circuit import check_stack_circuits
from tests.support.lasso import Lasso
from tests.support.stack_machine import StackState, check_stack_compiler


def _halts(code: str) -> bool:
    machine = _Machine(code, ScriptedIO(""))
    lasso = Lasso()
    while not machine.halted:
        stack = machine.stk
        if lasso.closes((machine.ind, machine.lst, stack[-1:]), len(stack)):
            return False
        try:
            machine.step()
        except HaltError:
            return True
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(3000):
        code = "".join(rng.choices("><+-[]", (4, 2, 5, 3, 3, 3), k=rng.randint(4, 16)))
        depth = 0
        for char in code:
            depth += (char == "[") - (char == "]")
            if depth < 0:
                break
        else:
            count[_halts(">" + code + "]" * depth)] += 1
    assert min(count) > 100, count


def test_a_stack_that_grows_forever_is_a_repeat() -> None:
    assert not _halts(">+[>+]")
    assert _halts(">+++[>+++[-]<-]")


def _cases(bodies: list[str]) -> str:
    """Return code that takes a top ``v >= 1`` off and runs ``bodies[v - 1]``.

    A body starts with the value below, which is not 0, on top.  It ends with a 0
    on top, and so does the whole, with one more.
    """
    code = ""
    for body in reversed(bodies):
        code = "-" + (f"[{code}]" if code else "") + f"<[{body}]>"
    return code


def compile_stack(states: list[StackState], _symbols: int, *, base: int = 255) -> str:
    """Return a program for ``states``, whose number is digits of ``base`` on top."""
    width = 1
    while base**width < len(states):
        width += 1

    def push(value: int) -> str:
        return ">" + "+" * value

    def number(i: int) -> str:
        return "".join(push(i // base**k % base + 1) for k in range(width))

    def go(i: int) -> str:
        return (number(i) if i < len(states) else ">") + ">"

    def act(state: StackState) -> str:
        if state[0] == "push":
            return push(state[1] + 2) + go(state[2])
        if state[0] == "print":
            return push(ord("0") + state[1]) + ".<" + go(state[2])
        if state[0] == "read":
            return "," + "-" * (ord("0") - 1) + _cases([*map(go, state[1])]) + "<"
        *targets, empty = state[1]
        # A 1 marks the bottom and is put back.
        return _cases([push(1) + go(empty), *map(go, targets)]) + "<"

    def choose(level: int, low: int) -> str:
        size = base**level
        return _cases(
            [
                choose(level - 1, i) + "<" if level else act(states[i])
                for i in range(low, min(low + base * size, len(states)), size)
            ]
        )

    # Two 1s at the bottom, so there is always a value that is not 0 below.
    return push(1) * 2 + number(0) + f"[{choose(width - 1, 0)}<<]"


@pytest.mark.medium
@pytest.mark.parametrize("base", [2, 255])
def test_every_one_stack_machine_compiles(base: int) -> None:
    check_stack_compiler(partial(compile_stack, base=base), _Machine)


@pytest.mark.medium
def test_it_evaluates_circuits() -> None:
    check_stack_circuits(compile_stack, _Machine)
