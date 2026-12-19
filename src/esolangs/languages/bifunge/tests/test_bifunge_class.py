"""Halting in Bifunge is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

from esolangs.languages.bifunge.interpreter import _Machine, _parse
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


def _halts(rows: list[str]) -> bool:
    """Decide a program that has a command to turn back at no edge.

    Once outside the source, the pointer runs in a straight line forever.
    """
    grid = _parse(rows)
    machine = _Machine(grid, ScriptedIO(""))
    lasso = Lasso()
    while not machine.halted:
        stack = machine.stack
        inside = 0 <= machine.y < len(grid) and 0 <= machine.x < len(grid[0])
        key = machine.ip, machine.output_bits, tuple(stack[-2:])
        if not inside or lasso.closes(key, len(stack)):
            return False
        machine.step()
    return True


def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    turns = {"across": 0, "halts": 0}
    for _ in range(3000):
        width, height = rng.randint(2, 4), rng.randint(2, 4)
        # All commands but input, with the turns and pushes more often.
        commands = rng.choices(
            [c for c in range(16) if c != 7],
            [1, 1, 1, 3, 1, 3, 3, 1, 3, 3, 1, 3, 1, 3, 3],
            k=width * height,
        )
        rows = []
        for start in range(0, width * height, width):
            row = commands[start : start + width]
            rows.append("".join(f"{c >> 2:02b}" for c in row))
            rows.append("".join(f"{c & 3:02b}" for c in row))
        turns["halts" if _halts(rows) else "across"] += 1
    assert min(turns.values()) > 100, turns


def test_a_stack_that_grows_forever_is_a_repeat() -> None:
    # Push 1 and turn, four times around.
    one, right, down = "1111", "0101", "0011"
    left, up = "1010", "1100"
    cells = [[right, one, down], [one, "0000", one], [up, one, left]]
    rows = []
    for row in cells:
        rows += ["".join(c[:2] for c in row), "".join(c[2:] for c in row)]
    assert not _halts(rows)
