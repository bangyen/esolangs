"""The race on both sides of the tree/plain-lookup crossing."""

import pytest

from esolangs.generation.grid import grid_area
from esolangs.generation.projection import essential_inputs
from esolangs.languages.laserfuck._runs import laserfuck_runs
from esolangs.languages.laserfuck.generator import (
    _laserfuck_lookup,
    _laserfuck_pool,
    _laserfuck_shipped,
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
        grids = [
            _laserfuck_pool(table, None),
            _laserfuck_lookup(table, essential_inputs(table, n), n),
        ]
        if n >= 8:
            grids.append(laserfuck_runs(table, essential_inputs(table, n), n))
        # The race before the accumulator lookup, which these tables do not bound.
        source = _laserfuck_shipped(table, len(table).bit_length() - 1)
        assert source in grids
        assert grid_area(source) == min(map(grid_area, grids))
        stream = ScriptedIO("1" * n + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(0))
        count_steps(machine, 10_000_000)
        machine.step()
        assert stream.getvalue() == table[-1] == "1"
        assert stream.reads == n
        assert stream.input_char() == ord("Q")


@pytest.mark.parametrize("heading", range(4))
def test_lookup_retires_its_inputs(heading: int) -> None:
    table = spread_table(7, _crossing(7))
    source = _laserfuck_lookup(table, essential_inputs(table, 7), 7)
    for row in ("0000000", "1010101", "1111111"):
        stream = ScriptedIO(row + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(heading))
        count_steps(machine, 10_000_000)
        machine.step()
        assert stream.getvalue() == table[int(row, 2)]
        assert stream.reads == 7
        assert stream.input_char() == ord("Q")
