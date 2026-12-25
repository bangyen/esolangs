"""ZTOALC L generator tests."""

import random
from itertools import pairwise
from unittest.mock import patch

import pytest

from esolangs.languages.ztoalc_l import generator, interpreter, walk
from esolangs.languages.ztoalc_l.walk import Walk
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.generator_support import assert_halves_in_step
from tests.support.witness_tables import parity

run_ztoalc_l = _runner("ztoalc_l")


def _tables(n: int, seed: int) -> list[str]:
    rnd = random.Random(seed)
    size = 1 << n
    return [
        "".join(rnd.choice("01") for _ in range(size)),
        "0" * size,
        "1" * size,
        parity(n),
        "0" * (size - 1) + "1",
    ]


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_every_row(n: int) -> None:
    for table in _tables(n, n):
        assert_runner_rows(run_ztoalc_l, generator.ztoalc_l(table), table)


def test_no_unwritten_cell_is_read() -> None:
    """The page leaves new cells unstated, so answers cannot depend on them."""
    for n in (1, 3, 5):
        for table in _tables(n, 100 + n):
            program = generator.ztoalc_l(table)
            with patch.object(interpreter, "_NEW_CELL", 7):
                assert_runner_rows(run_ztoalc_l, program, table)


def test_every_row_n8_random() -> None:
    table = _tables(8, 8)[0]
    assert_runner_rows(run_ztoalc_l, generator.ztoalc_l(table), table)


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


def test_shortest_walks_hold_their_commands() -> None:
    for commands in (*range(1, 80), 300, 2000):
        shortest = walk.shortest_walk(commands)
        _check(shortest, commands)
        assert sum(steps for _, steps in shortest) == commands
        assert walk._size(shortest) < (25 if commands < 14 else 12) * commands


def test_a_line_is_free_only_if_the_walk_can_leave_it() -> None:
    """A narrow window walls the local rule in, and it says so."""
    assert walk._steered(300, 60) is None


def test_equal_subfunctions_share_an_array() -> None:
    table = ("0110" + "1111") * (1 << 5)
    program = generator.ztoalc_l(table)
    assert program.count("= [50]") <= 6
    assert_runner_rows(run_ztoalc_l, program, table)


def test_an_ignored_input_weighs_nothing() -> None:
    table = "".join("01"[(row >> 4 & 3) > (row & 3)] for row in range(64))
    program = generator.ztoalc_l(table)
    assert program.count("v[input] += 0") == 2
    assert_runner_rows(run_ztoalc_l, program, table)


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("ZTOALC L", 407)
