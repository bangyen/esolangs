"""suffolk generator tests."""

import random
from itertools import product

import pytest

from esolangs.languages.suffolk import generator as boolean
from esolangs.languages.suffolk._quarters import (
    _GRAY,
    COUNTS,
    TOP,
    _cheapest,
    hosted,
    moves,
)
from tests.generators.boolean_runners import _runner
from tests.support.witness_tables import row_bits

run_suffolk = _runner("suffolk")


class TestSuffolk:
    @pytest.mark.parametrize(
        "table",
        ["11111110", "1111111111111110", "0111111111111111", "11111100"],
    )
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted print stage answers the original table, not its flip."""
        n = (len(table) - 1).bit_length()
        program = boolean.suffolk(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_suffolk(program, [str(b) for b in bits])
            assert got == table[combo], f"inputs {bits}"


def test_counts_reach_every_rows_levels() -> None:
    """Swept from each row, the clamped cells hold levels answering its columns."""
    table = format(random.Random(1847).getrandbits(1 << 9), "0512b")
    start, *later = moves(table)
    rows = [(start, (0,) * len(start)), *hosted(later)]
    for row in range(len(rows)):
        cells = [0] * len(COUNTS)
        for at in reversed(range(len(rows))):
            down = max(0, at - row)
            for cell, (count, free) in enumerate(zip(*rows[at], strict=True)):
                cells[cell] += free
                for _ in range(count):
                    cells[cell] = max(0, cells[cell] + 1 - down)
        first, second = (
            sum(n * by[level] for n, by in zip(cells, COUNTS, strict=True))
            for level in (0, 1)
        )
        assert 0 <= first <= TOP
        assert 0 <= second <= TOP
        answers = [(at - b) % 4 in (1, 2) for at in (second, first) for b in (0, 1)]
        quarter = len(rows)
        assert answers == [table[row + quarter * k] == "1" for k in range(4)]


def test_every_row_has_a_next_move() -> None:
    """Whatever levels the rows so far may end at, some move reaches the next row's."""
    seen = {frozenset({(0, 0)})}
    left = [*seen]
    while left:
        levels = left.pop()
        for classes in product(_GRAY.values(), repeat=2):
            ends = frozenset(
                (x, y)
                for x, y in product(*(range(at, TOP + 1, 4) for at in classes))
                if any((x - u, y - v) in _cheapest() for u, v in levels)
            )
            assert ends
            if ends not in seen:
                seen.add(ends)
                left.append(ends)
