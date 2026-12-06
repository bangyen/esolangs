"""Native certificates on both sides of the default tree/lookup crossing."""

import pytest

from esolangs.generation.grid import grid_area
from esolangs.languages.laserfuck.generator import (
    _laserfuck_default,
    _laserfuck_pool,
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
        source = _laserfuck_default(table, len(table).bit_length() - 1)
        assert source == (lookup if ones == first else tree)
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
            assert written.bits == workspace(n, source)
            if n >= 8:
                assert steps == execution(n, source)
    assert max(sizes) == area(n, "")
    if n == 9:
        _check_shared_area_signature_threshold()


def test_seven_input_tree_execution() -> None:
    table = spread_table(7, crossing(7), merge_pair=True)
    source = _laserfuck_default(table, len(table).bit_length() - 1)
    assert len(source.splitlines()) == 45
    for heading in range(4):
        stream = ScriptedIO("1111111")
        machine = _Machine(source.splitlines(), stream, FirstDraw(heading))
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        machine.step()
        assert stream.getvalue() == table[-1] == "1"
        assert stream.reads == 7
        assert steps == execution(7, source) + 2 * (heading in (1, 2))


def _check_shared_area_signature_threshold() -> None:
    """Check the finite interval before the exponential slot bound takes over."""
    for n in range(19, 42):
        first = crossing(n)
        group_bits = n // 2 + 2
        groups = 1 << group_bits
        for ones in (first - 1, first):
            depth = (ones - 1).bit_length()
            tail = n - depth
            slots = 1 << (depth - group_bits - 1)
            assert (slots - 1) * (tail - 1) >= group_bits
            assert 6 * groups * (groups + 3) > race_areas(n, ones)[1]
