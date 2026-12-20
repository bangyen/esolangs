"""Machines on a ring of bits, whose halting is hard: docs/proofs/halting-cost.md.

A state has, for a 0 and for a 1 in its cell, the bit to write and the state to go to.
The head then moves on by one cell.  All cells start at 0, and a state past the last
one halts.
"""

from __future__ import annotations

import random

type Ring = list[tuple[tuple[int, int], tuple[int, int]]]

#: Writes a 1 in each cell, and halts after a round at the first one.
FILL: Ring = [((1, 0), (1, 1))]


def simulate(ring: Ring, size: int, cap: int) -> tuple[list[int], int] | None:
    """Return the cells and the steps at the halt, or None if it takes too long."""
    cells, state = [0] * size, 0
    for step in range(cap):
        if state == len(ring):
            return cells, step
        cells[step % size], state = ring[state][cells[step % size]]
    return None


def cases(
    size: int, count: int, *, least: int, cap: int
) -> list[tuple[Ring, list[int]]]:
    """Return random machines that halt after ``least`` steps or more, and the cells."""
    rng = random.Random(0)
    found = [(FILL, [1] * size)]
    while len(found) < count:
        states = rng.randint(2, 4)
        ring: Ring = [
            (
                (rng.randrange(2), rng.randrange(states + 1)),
                (rng.randrange(2), rng.randrange(states + 1)),
            )
            for _ in range(states)
        ]
        ran = simulate(ring, size, cap)
        if ran and ran[1] >= least:
            found.append((ring, ran[0]))
    return found


def endless(size: int) -> Ring:
    """Return a machine that uses its ring and never halts."""
    ring: Ring = [((1, 1), (0, 0)), ((0, 0), (1, 1))]
    assert simulate(ring, size, 5000) is None
    return ring
