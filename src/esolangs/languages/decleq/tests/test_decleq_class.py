"""Halting in Decleq is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.decleq.interpreter import _advance, _operands


def _halts(memory: tuple[int, ...]) -> bool:
    """Decide a program that reads no input, by the first state that repeats.

    A write stores one less than a value that was there, so no value is ever
    more than the greatest of the source.  One far below zero is as good as any
    other: no such cell exists.
    """
    floor = -max(len(memory), *memory) - 4
    state = 0, memory
    seen = set()
    while 0 <= state[0] < len(state[1]):
        if state in seen:
            return False
        seen.add(state)
        if _operands(state)[0] == -1:
            return True
        try:
            counter, cells = _advance(state)
        except HaltError:
            return True
        state = counter, tuple(max(cell, floor) for cell in cells)
    return True


def _runs(memory: tuple[int, ...], steps: int) -> bool:
    """Return whether the program is still running after some steps."""
    state = 0, memory
    for _ in range(steps):
        if not 0 <= state[0] < len(state[1]) or _operands(state)[0] == -1:
            return False
        try:
            state = _advance(state)
        except HaltError:
            return False
    return True


@pytest.mark.medium
def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(3000):
        size = rng.choice((6, 9, 12))
        memory = tuple(
            rng.randrange(0, size, 3) if k % 3 == 2 else rng.randint(-1, size + 2)
            for k in range(size)
        )
        halts = _halts(memory)
        count[halts] += 1
        # Nothing here takes longer to halt than this.
        assert halts != _runs(memory, 500), memory
    assert min(count) > 100, count
