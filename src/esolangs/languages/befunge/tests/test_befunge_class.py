"""Halting in Befunge-93 is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.befunge.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


def _halts(rows: list[str]) -> bool:
    """Decide a program without ``?``; no command takes more than three values.

    The grid and a value are finite too, but a run through all of either is long:
    the programs below have no ``p`` and no arithmetic.
    """
    machine = _Machine(rows, ScriptedIO(""))
    lasso = Lasso()
    while not machine.halted:
        state = machine.state
        stack = machine.stack
        key = state.cursor, state.grid, state.string, tuple(stack[-3:])
        if lasso.closes(key, len(stack)):
            return False
        try:
            machine.step()
        except HaltError:
            return True
    return True


@pytest.mark.medium
def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(1500):
        rows = ["".join(rng.choices("00123!!`:\\$><v^_|#g@", k=5)) for _ in range(4)]
        count[_halts(rows)] += 1
    assert min(count) > 100, count
