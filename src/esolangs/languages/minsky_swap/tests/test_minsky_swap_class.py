"""Halting in Minsky Swap is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

from esolangs.languages.minsky_swap.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


def _halts(code: str) -> bool:
    """Decide a program, with each register in turn as the stack.

    A jump needs a 0 in the register, and only a jump repeats a command.  So a run
    that goes on forever has one register below the length of the code, again and
    again, and the pair of that register and the place repeats.
    """
    machine = _Machine(code, ScriptedIO(""))
    size = len(machine.prog)
    lassos = Lasso(), Lasso()
    while not machine.halted:
        registers = machine.reg
        if min(registers) >= size:
            return True
        for which, lasso in enumerate(lassos):
            height = registers[which]
            key = machine.ind, machine.ptr, registers[1 - which], height > 0
            if lasso.closes(key, height):
                return False
        machine.step()
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(3000):
        size = rng.randint(3, 10)
        code = "".join(rng.choices("+~*", (2, 2, 1), k=size))
        jumps = " ".join(str(rng.randint(1, size + 1)) for _ in range(code.count("~")))
        count[_halts(f"{code}\n{jumps}")] += 1
    assert min(count) > 100, count


def test_a_register_that_grows_forever_is_a_repeat() -> None:
    assert not _halts("*+*~\n1")
