"""ZTOALC L generator tests."""

from itertools import pairwise

import pytest

from esolangs.languages.ztoalc_l import walk
from esolangs.languages.ztoalc_l.walk import Walk


def _check(walk: Walk, commands: int) -> None:
    """Every link holds, no line repeats, and the commands all fit."""
    lines = [line for line, _ in walk]
    assert len(set(lines)) == len(lines)
    assert walk[-1] == (2, True)
    assert sum(steps for _, steps in walk) >= commands
    for (line, steps), (after, _) in pairwise(walk):
        collatz = 3 * line + 1 if line % 2 else line // 2
        assert after == (collatz if steps else line + 1)


def test_slotted_walks_never_repeat() -> None:
    """The walk behind the size bound, within its lines and jumps."""
    for commands in (*range(1, 60), *range(60, 3000, 113), 20000):
        slotted = walk._slotted(commands)
        _check(slotted, commands)
        base = 4 * commands + 1695
        assert max(line for line, _ in slotted) < 4 * base + 4
        jumps = sum(not steps for _, steps in slotted)
        assert jumps < 2.5 * len(slotted) / 3.5


@pytest.mark.medium
def test_looped_walks_test_the_line_under_the_loop() -> None:
    """One is found whatever follows, and each test jumps back into its loop."""
    before, lead, body, tail = 29, 5, 7, 2
    for after in (*range(20, 160, 9), *range(200, 1200, 199)):
        found = walk.looped_walk(before, lead, body, tail, after)
        assert found is not None
        looped, spare = found
        inner = before + lead + spare[0]
        test = inner + body + spare[1]
        end = test + 1 + tail + spare[2]
        _check(looped, end + 1 + after)
        lines = [line for line, _ in looped]
        held = [at for at, (_, steps) in enumerate(looped) if steps]
        for first, last in ((inner, test), (before, end)):
            back = lines.index(looped[held[last]][0] + 1)
            assert held[first - 1] < back <= held[first]
