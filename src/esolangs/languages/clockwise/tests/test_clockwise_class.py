"""Halting in Clockwise is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

from esolangs.languages.clockwise.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


def _halts(rows: list[str]) -> bool:
    """Decide a program by its accumulator, a stack with a sign."""
    machine = _Machine(rows, ScriptedIO("0"))
    lasso = Lasso()
    while not machine.halted:
        *control, value, out, offset = machine._core
        # A parity test reads the last bit, which the height alone does not show.
        key = *control, out, offset, (value > 0) - (value < 0), value % 2
        if lasso.closes(key, abs(value)):
            return False
        try:
            machine.step()
        except ValueError:
            return True
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(5000):
        size = rng.randint(4, 6)
        rows = [rng.choices("+-R?!.; S", (3, 1, 3, 3, 2, 1, 1, 6, 1), k=size)]
        rows += [rng.choices("+-R?!  ", k=size) for _ in range(size - 1)]
        # A ring of turns keeps more of the runs inside.
        for row, col in ((0, -1), (-1, -1), (-1, 0)):
            rows[row][col] = "R"
        count[_halts(["".join(row) for row in rows])] += 1
    assert min(count) > 20, count


def test_an_accumulator_that_grows_forever_is_a_repeat() -> None:
    assert not _halts([" ?+R", "    ", " R R"])
