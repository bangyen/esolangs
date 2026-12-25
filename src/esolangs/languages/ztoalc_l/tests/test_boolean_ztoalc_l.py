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


def test_looped_walks_test_the_line_under_the_loop() -> None:
    """One is found whatever follows the loop, and its test jumps back into it."""
    for after in (*range(42, 200), *range(200, 1200, 97)):
        found = walk.looped_walk(13, 5, after)
        assert found is not None
        looped, spare = found
        _check(looped, 13 + 5 + spare + 1 + after)
        held = [at for at, (_, steps) in enumerate(looped) if steps]
        test = looped[held[13 + 5 + spare]][0]
        first = [line for line, _ in looped].index(test + 1)
        assert held[12] < first <= held[13]
