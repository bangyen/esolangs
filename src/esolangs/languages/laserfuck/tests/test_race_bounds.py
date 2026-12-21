"""Native certificates on both sides of the tree/plain-lookup crossing."""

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
from esolangs.languages.laserfuck.proof_formulas import (
    area,
    crossing,
    execution,
    race_areas,
    workspace,
)
from esolangs.languages.laserfuck.tests.resource_witnesses import spread_table
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.randomness import FirstDraw
from tests.support.generator_support import measure_run


@pytest.mark.medium
@pytest.mark.parametrize("n", [7, 8, 9])
def test_crossing_witnesses(n: int) -> None:
    first = crossing(n)
    sizes = []
    for ones in (first - 1, first):
        table = spread_table(n, ones)
        tree, lookup = _laserfuck_pool(table, None), _laserfuck_weighted(table)
        assert (grid_area(tree), grid_area(lookup)) == race_areas(n, ones)
        others = [_laserfuck_snaked(table)]
        if n >= 8:
            others += [laserfuck_chunks(table, n, split) for split in chunk_splits(n)]
        source = _laserfuck_default(table, len(table).bit_length() - 1)
        assert source in (tree, lookup, *others)
        assert grid_area(source) == min(map(grid_area, (tree, lookup, *others)))
        sizes.append(grid_area(source))
        stream = ScriptedIO("1" * n + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(0))
        steps, written = measure_run(machine)
        machine.step()
        written.sample(machine.workspace_snapshot())
        assert stream.getvalue() == table[-1] == "1"
        assert stream.reads == n
        assert stream.input_char() == ord("Q")
        if ones == first:
            assert written.bits <= workspace(n, source)
            if n >= 8:
                assert steps <= execution(n, source)
    # The other lookups undercut the plain one, so the bound holds loosely.
    assert max(sizes) <= area(n, "")


@pytest.mark.parametrize("heading", range(4))
def test_weighted_lookup_retires_its_inputs(heading: int) -> None:
    table = spread_table(7, crossing(7))
    source = _laserfuck_weighted(table)
    for row in ("0000000", "1010101", "1111111"):
        stream = ScriptedIO(row + "Q")
        machine = _Machine(source.splitlines(), stream, FirstDraw(heading))
        steps, written = measure_run(machine)
        machine.step()
        written.sample(machine.workspace_snapshot())
        assert stream.getvalue() == table[int(row, 2)]
        assert stream.reads == 7
        assert stream.input_char() == ord("Q")
        assert steps <= execution(7, source) + 2
        assert written.bits <= workspace(7, source)
