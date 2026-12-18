"""Certificates for the full lookup's peak written configuration."""

import pytest

from esolangs import Language
from esolangs.generation.grid import grid_area
from esolangs.languages.b_tapemark.generator import grid_row_bits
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
    if n == 1:
        assert maximum == _workspace(n, "")
        assert area == _cells(n, "")
    else:
        # Every two-input table neither constant nor symmetric has a constant
        # half, whose exit ships smaller: the full layout's bounds stand loose.
        assert (maximum, area) == (1384, 308)
        assert maximum < _workspace(n, "")
        assert area < _cells(n, "")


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
    assert workspace(n, language.generate(parity(n)).source) < full


def test_projected_ceiling_before_asymptotic_cutoff() -> None:
    from esolangs.languages.b_tapemark.tests.formulas import _workspace_2d

    for n in range(9, 13):
        t = 128  # m <= 7 wide ceiling; m >= 8 takes the smaller 2D grid.
        program_xy = ((3 * t + n + 14) * (9 * n + 3)).bit_length() + 1
        data_xy = (3 * t + 3 * n + 12).bit_length() + (2 * n + 5).bit_length() + 2
        ceiling = (
            (5 * t + 50 * n + 14) * (8 + program_xy)
            + (t + 3 * n) * (8 + data_xy)
            + program_xy
            + data_xy
            + 4
            + n.bit_length()
        )
        full = _workspace(n, "")
        assert ceiling < full, n
        assert _workspace_2d(n - 1) < full, n


@pytest.mark.parametrize(
    "n",
    [
        pytest.param(9, marks=pytest.mark.medium),
        pytest.param(10, marks=pytest.mark.slow),  # 8.0-11.5 s on CI.
    ],
)
def test_folded_workspace_witness(n: int) -> None:
    # Parity with row 1 flipped: the full lookup, since it does not count.
    table = asymmetric(n)[0]
    source = Language("B-tapemark").generate(table).source
    # Zero east bits widen x; one south bits keep y far negative.  The
    # all-ones row fell 12 bits short at n=9 and 15 at n=10.
    a = grid_row_bits(n)
    worst = int("0" + "1" * (a - 1) + "0" * (n - a), 2)
    peaks = [_native_peak(source, table, n, row) for row in (0, worst, worst + 1)]
    assert peaks[0] < max(peaks[1:]) == _workspace(n, "")
