"""ZTOALC L generator tests."""

from itertools import pairwise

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
