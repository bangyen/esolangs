"""ZTOALC L generator tests."""

import random
from itertools import pairwise, product
from unittest.mock import patch

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.ztoalc_l import generator, interpreter, walk
from esolangs.languages.ztoalc_l.walk import Walk
from tests.generators.boolean_runners import _runner, assert_runner_rows

run_ztoalc_l = _runner("ztoalc_l")
#: The walk, constant, lookup (n=5) and packed (n=7) routes ship on these.
_UNSTATED = (
    "01101000",
    "11111111",
    f"{random.Random(0).getrandbits(32):032b}",
    f"{random.Random(0).getrandbits(128):0128b}",
)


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
    """Each test jumps back into its loop, however many commands lead to it."""
    lead, body, tail = 5, 7, 2
    for before, after in product((27, 33, 45), (*range(20, 44, 3), 146, 275, 1000)):
        found = walk.looped_walk(before, after)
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


def test_no_unwritten_cell_is_read() -> None:
    """The page leaves new cells unstated, so answers cannot depend on them."""
    with patch.object(interpreter, "_NEW_CELL", 7):
        for table in _UNSTATED:
            # A packed row costs ~70 ms: every 17th of them.
            rows = range(0, len(table), 17 if len(table) > 64 else 1)
            program = generator.ztoalc_l(table)
            assert_runner_rows(run_ztoalc_l, program, table, rows=rows)


def test_a_cell_left_unwritten_is_caught() -> None:
    """Control: a lookup that leaves ``v[48]`` and ``v[49]`` to the default fails."""
    lookup = generator._lookup

    def unwritten(*args: object) -> list[str]:
        return [c for c in lookup(*args) if c not in {"v[48] = 0", "v[49] = 0"}]

    table = _UNSTATED[2]
    with patch.object(generator, "_lookup", unwritten):
        program = generator.ztoalc_l(table)
    assert_runner_rows(run_ztoalc_l, program, table)
    with (
        patch.object(interpreter, "_NEW_CELL", 7),
        pytest.raises((AssertionError, HaltError)),
    ):
        assert_runner_rows(run_ztoalc_l, program, table)
