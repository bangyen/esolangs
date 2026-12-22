"""The race on both sides of the tree/plain-lookup crossing."""

import pytest

from esolangs.generation.grid import grid_area
from esolangs.languages.laserfuck._chunks import chunk_splits, laserfuck_chunks
from esolangs.languages.laserfuck.generator import (
    _laserfuck_default,
    _laserfuck_pool,
    _laserfuck_snaked,
    _laserfuck_weighted,
)
from esolangs.languages.laserfuck.interpreter import _Machine
from esolangs.languages.laserfuck.tests.resource_witnesses import spread_table
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import FirstDraw
from tests.support.event_io import count_steps


def _crossing(n: int) -> int:
    """First positive-row count at which the full lookup can win, n ≥ 7."""
    width = 12 * n + 32
    intercept = 3 * (4 * (1 << n) + 53 * n + 8)
    for depth in range(n):
        endpoint = 1 << depth
        slope = width * (n - depth) + 3
        gap = intercept - width * endpoint
        if slope * endpoint >= gap:
            return (gap + slope - 1) // slope
    raise AssertionError("the full parity tree exceeds the half-full lookup")


@pytest.mark.medium
@pytest.mark.parametrize("n", [7, 8, 9])
def test_crossing_witnesses(n: int) -> None:
    first = _crossing(n)
    for ones in (first - 1, first):
        table = spread_table(n, ones)
        tree, lookup = _laserfuck_pool(table, None), _laserfuck_weighted(table)
        others = [_laserfuck_snaked(table)]
        if n >= 8:
            others += [laserfuck_chunks(table, n, split) for split in chunk_splits(n)]
        source = _laserfuck_default(table, len(table).bit_length() - 1)
        assert source in (tree, lookup, *others)
        assert grid_area(source) == min(map(grid_area, (tree, lookup, *others)))
        stream = ScriptedIO("1" * n + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(0))
        count_steps(machine, 10_000_000)
        machine.step()
        assert stream.getvalue() == table[-1] == "1"
        assert stream.reads == n
        assert stream.input_char() == ord("Q")


@pytest.mark.parametrize("heading", range(4))
def test_weighted_lookup_retires_its_inputs(heading: int) -> None:
    table = spread_table(7, _crossing(7))
    source = _laserfuck_weighted(table)
    for row in ("0000000", "1010101", "1111111"):
        stream = ScriptedIO(row + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(heading))
        count_steps(machine, 10_000_000)
        machine.step()
        assert stream.getvalue() == table[int(row, 2)]
        assert stream.reads == 7
        assert stream.input_char() == ord("Q")
