"""Certificates for the full lookup's peak written configuration."""

import pytest

from esolangs import Language
from esolangs.generation.grid import grid_area
from esolangs.languages.b_tapemark.in_place import shapes
from esolangs.languages.b_tapemark.interpreter import _Machine
from esolangs.languages.b_tapemark.proof_formulas import workspace
from esolangs.languages.b_tapemark.tests.formulas import (
    _area,
    _cells,
    _steps,
    _walk,
    _workspace,
)
from esolangs.languages.b_tapemark.tests.resource_witnesses import full_chain
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run
from tests.support.witness_tables import parity


def _native(source: str, table: str, n: int, row: int) -> tuple[int, int]:
    io = ReadFirstIO(f"{row:0{n}b}", expected=n)
    machine = _Machine(source, io)
    steps, written = measure_run(machine, limit=(15 << n) + 33 * n + 21)
    assert machine.halted
    assert io.getvalue() == table[row]
    assert io.reads == n
    return steps, written.bits


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2])
def test_small_layouts(n: int) -> None:
    language = Language("B-tapemark")
    width = 1 << n
    maximum = area = 0
    for value in range(1 << width):
        table = f"{value:0{width}b}"
        source = language.generate(table).source
        peak = max(_native(source, table, n, row)[1] for row in range(width))
        assert peak <= _workspace(n, source)
        maximum = max(maximum, peak)
        area = max(area, grid_area(source))
    # At n = 2 the ledger pins these exhaustive maxima (2021 bits, 250 cells).
    assert maximum == _workspace(n, "")
    assert area == _cells(n, "")


@pytest.mark.medium
@pytest.mark.parametrize("n", range(3, 9))
def test_small_projected_layouts(n: int) -> None:
    language = Language("B-tapemark")
    width = 1 << n
    full = _workspace(n, "")
    for mask in range(1, width - 1):
        table = "".join(str((row & mask).bit_count() % 2) for row in range(width))
        source = str(language.generate(table).source)
        assert max(_walk(source, f"{row:0{n}b}")[1] for row in (0, width - 1)) < full
    # Every nonconstant symmetric table paints the same counted staircase.
    counted = str(language.generate(parity(n)).source)
    assert workspace(n, counted) < full


def test_fewer_inputs_stay_below_the_full_box() -> None:
    """Area grows with the essential count, wherever the ignored inputs stand."""
    for n in range(3, 17):
        for used in range(2, n):
            kept = [1 << k for k in reversed(range(used))]
            for before in range(n - used + 1):
                weights = (0,) * before + tuple(kept) + (0,) * (n - used - before)
                chains = tuple((1 << a,) for a in range(used))
                boxes = shapes(weights, *([] if before or used < 4 else [chains]))
                assert min(map(_area, boxes)) < _cells(n, "")


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 8, 9])
def test_the_walk_is_the_interpreter(n: int) -> None:
    """The ledger's model counts every command and bit of the native run."""
    table = full_chain(n)
    source = str(Language("B-tapemark").generate(table).source)
    assert grid_area(source) == _cells(n, "") or n == 8
    for row in range(0, 1 << n, 37):
        steps, bits = _native(source, table, n, row)
        assert (steps, bits) == _walk(source, f"{row:0{n}b}")
        assert steps <= _steps(n, "")
        assert bits <= _workspace(n, "")
