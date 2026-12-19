"""Certificates for the full lookup's peak written configuration."""

import pytest

from esolangs import Language
from esolangs.generation.grid import grid_area
from esolangs.languages.b_tapemark.generator import grid_row_bits, grid_shape
from esolangs.languages.b_tapemark.interpreter import _Machine
from esolangs.languages.b_tapemark.proof_formulas import workspace
from esolangs.languages.b_tapemark.tests.formulas import _cells, _workspace
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run
from tests.support.witness_tables import asymmetric, parity


def _native_peak(source: str, table: str, n: int, row: int) -> int:
    io = ReadFirstIO(f"{row:0{n}b}", expected=n)
    machine = _Machine(source, io)
    _, written = measure_run(machine, limit=(15 << n) + 33 * n + 11)
    assert machine.halted
    assert io.getvalue() == table[row]
    assert io.reads == n
    return written.bits


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2])
def test_small_layouts(n: int) -> None:
    language = Language("B-tapemark")
    width = 1 << n
    maximum = area = 0
    for value in range(1 << width):
        table = f"{value:0{width}b}"
        source = language.generate(table).source
        peak = max(_native_peak(source, table, n, row) for row in range(width))
        assert peak <= _workspace(n, source)
        maximum = max(maximum, peak)
        area = max(area, grid_area(source))
    # At n = 2 the ledger pins these exhaustive maxima (1446 bits, 255 cells).
    assert maximum == _workspace(n, "")
    assert area == _cells(n, "")


@pytest.mark.medium
@pytest.mark.parametrize("n", range(3, 9))
def test_small_projected_layouts(n: int) -> None:
    language = Language("B-tapemark")
    width = 1 << n
    full = _workspace(n, "")
    for mask in range(width - 1):
        table = "".join(str((row & mask).bit_count() % 2) for row in range(width))
        assert workspace(n, language.generate(table).source) < full
    # Every nonconstant symmetric table paints the same counted staircase.
    counted = language.generate(parity(n)).source
    if n == 3:  # The ceiling is 2347 bits there, over the grid's 2342.
        peaks = [_native_peak(counted, parity(n), n, row) for row in range(width)]
        assert max(peaks) < full
    else:
        assert workspace(n, counted) < full


def test_fewer_inputs_stay_below_the_full_grid() -> None:
    """Area and marks grow with the essential count at every priced arity."""
    for n in range(3, 40):
        areas = [
            width * height
            for m in range(2, n + 1)
            for width, height in [grid_shape(n, m, grid_row_bits(n, m))]
        ]
        assert areas == sorted(areas)


@pytest.mark.parametrize(
    "n",
    [
        pytest.param(9, marks=pytest.mark.medium),
        pytest.param(10, marks=pytest.mark.slow),  # 8.0-11.5 s on CI.
    ],
)
def test_grid_workspace_witness(n: int) -> None:
    # Parity with row 1 flipped: the full lookup, since it does not count.
    table = asymmetric(n)[0]
    source = Language("B-tapemark").generate(table).source
    # Zero bits only move the marks further from the origin.
    zeros, ones = (_native_peak(source, table, n, row) for row in (0, (1 << n) - 1))
    assert ones < zeros == _workspace(n, "")
