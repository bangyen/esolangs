"""Native extrema across counted profiles and at address-width transitions."""

import pytest

from esolangs.languages.monotonic_boolfuck.generator import (
    _flat_tape,
    monotonic_boolfuck,
)
from esolangs.languages.monotonic_boolfuck.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState


def _measure(source: str, n: int, row: int, bit: str) -> tuple[int, int]:
    stream = ScriptedIO(f"{row:0{n}b}")
    machine = _Machine(source, stream)
    written = WrittenState(machine.workspace_snapshot())
    steps = 0
    while not machine.halted:
        machine.step()
        written.sample(machine.workspace_snapshot())
        steps += 1
    assert stream.getvalue() == bit
    assert stream.progress() == n
    return steps, written.bits


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_small_profiles(n: int) -> None:
    rows = 1 << n
    sizes, runs, spaces = [], [], []
    width = rows if n <= 2 else n + 1
    for value in range(1 << width):
        outputs = f"{value:0{width}b}"
        table = (
            outputs
            if n <= 2
            else "".join(outputs[row.bit_count()] for row in range(rows))
        )
        source = monotonic_boolfuck(table)
        sizes.append(len(source))
        for row, bit in enumerate(table):
            steps, bits = _measure(source, n, row, bit)
            runs.append(steps)
            spaces.append(bits)
    if n <= 2:
        assert max(sizes) == (33, 56)[n - 1]
    assert max(runs) == (34, 58, 89, 125)[n - 1]
    assert max(spaces) == (29, 41, 60, 87)[n - 1]


@pytest.mark.parametrize("n", [7, 8, 11, 16])
def test_joint_workspace_and_command_witness(n: int) -> None:
    table = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    source = monotonic_boolfuck(table)
    assert len(source) == 18 * n + 14


@pytest.mark.medium
def test_five_input_flat_ceiling() -> None:
    # Cells only grow, so a run writes its final cells plus its control and
    # cursor peaks.  Restoring a single-zero table's odd cell where a row
    # leaves it unset gives that row's ceiling over all top-63 flat tables:
    # every table agrees on it, and row 13's zero reaches the maximum.  The
    # word tree now beats most of them, so the layout is called directly.
    ceilings: dict[int, set[int]] = {}
    for zero in range(31):
        table = "1" * zero + "0" + "1" * (31 - zero)
        source = _flat_tape((16, 8, 4, 2, 1), table)
        cell = 2 * zero + 1 - 63
        for row in range(32):
            stream = ScriptedIO(f"{row:05b}")
            machine = _Machine(source, stream)
            written = WrittenState(machine.workspace_snapshot())
            while not machine.halted:
                machine.step()
                written.sample(machine.workspace_snapshot())
            missing = cell not in machine.ones
            restored = written.bits + missing * (cell.bit_length() + 1)
            ceilings.setdefault(row, set()).add(restored)
            if (zero, row) == (13, 15):
                assert written.bits == 257
    assert all(len(values) == 1 for values in ceilings.values())
    assert max(max(values) for values in ceilings.values()) == 257
