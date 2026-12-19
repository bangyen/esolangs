"""Halting in BFStack is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

from esolangs.exceptions import HaltError
from esolangs.languages.bfstack.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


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
