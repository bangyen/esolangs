"""Native extrema across counted profiles and at address-width transitions."""

import pytest

from esolangs.languages.monotonic_boolfuck.generator import monotonic_boolfuck
from esolangs.languages.monotonic_boolfuck.interpreter import _Machine
from esolangs.languages.monotonic_boolfuck.proof_formulas import workspace_terms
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
        assert max(sizes) == (37, 85)[n - 1]
    assert max(runs) == (34, 55, 145, 208)[n - 1]
    assert max(spaces) == (25, 31, 142, 222)[n - 1]


@pytest.mark.parametrize("n", [5, 7, 8, 11, 16])
def test_joint_workspace_and_command_witness(n: int) -> None:
    table = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    source = monotonic_boolfuck(table)
    assert len(source) == 5 * n**2 + 27 * n + 16
    assert _measure(source, n, len(table) - 1, "1") == (
        len(source) + n,
        workspace_terms(n, "")["V"],
    )
