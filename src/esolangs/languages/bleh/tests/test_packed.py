"""Packed lookup selection, its price, and ignored inputs."""

import pytest

from checks.certification.resource_evidence import resource_bounds
from esolangs.exceptions import HaltError
from esolangs.languages.bleh.generator import _Diagram, bleh
from esolangs.languages.bleh.interpreter import _Machine, _prepare_source
from esolangs.languages.bleh.packed import (
    IGNORE,
    QUAD,
    block_bits,
    packed,
    packed_size,
)
from esolangs.languages.bleh.tests.formulas import workspace_witness
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import measure_run


@pytest.mark.parametrize("n", [1, 2, 3, pytest.param(4, marks=pytest.mark.medium)])
def test_exhaustive_size(n: int) -> None:
    check_exhaustive_size("Bleh", n)


def test_diagram_price_is_its_length() -> None:
    """The race compares prices; a fused selector once counted twice."""
    for n in (3, 4, 5, 6):
        parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
        for table in (parity, workspace_witness(n), "0110" * (1 << (n - 2))):
            for plan in (_Diagram(table, q, o) for q in (0, 1) for o in (0, 1)):
                unused = len(QUAD) * (plan.quads and not plan.fused)
                unused += len(IGNORE) * (plan.skips and "o " not in plan.emit())
                assert len(plan.emit()) == plan.size - unused
            assert len(bleh(table)) <= packed_size(n)


@pytest.mark.parametrize("n", [5, 6, 10, 12])
def test_packed_rows(n: int) -> None:
    table = workspace_witness(n)
    source = bleh(table)
    assert source == packed(table, n)
    assert len(source) == packed_size(n)
    image = _prepare_source(source)
    cap = resource_bounds("Bleh")["workspace"].formula(n, source)
    k = block_bits(n)
    for row in range(1 << n) if n <= 6 else (0, 1, len(table) // 3, len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        steps, written = measure_run(_Machine(image, io), limit=16 * n + (2 << k))
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
        assert written.bits <= cap
    assert steps == 12 * n + (2 << k) + 2 * ((n - k) // 2) + 1


def test_packed_validates_every_input() -> None:
    n = 6
    image = _prepare_source(bleh(workspace_witness(n)))
    for d in range(n):
        for bad in ("", "x"):
            io = ReadFirstIO("1" * d + bad, expected=n)
            with pytest.raises(HaltError, match="no branch of Bleh function u matches"):
                count_steps(_Machine(image, io), 400)
            assert io.getvalue() == ""


@pytest.mark.parametrize("ignored", [(0,), (3,), (7,), (6,), (0, 1, 7), (4, 5, 6)])
def test_ignored_inputs_are_read_in_order(ignored: tuple[int, ...]) -> None:
    n = 8
    keep = [d for d in range(n) if d not in ignored]
    inner = workspace_witness(len(keep))
    rows = [f"{row:08b}" for row in range(1 << n)]
    table = "".join(inner[int("".join(bits[d] for d in keep), 2)] for bits in rows)
    bounds = resource_bounds("Bleh")
    for source in (packed(table, n), bleh(table)):
        image = _prepare_source(source)
        for row in (0, 85, 170, 255):
            io = ReadFirstIO(f"{row:08b}!", expected=n)
            steps, written = measure_run(_Machine(image, io), limit=1000)
            assert io.getvalue() == table[row]
            assert io.input_char() == ord("!")
            assert steps <= bounds["execution"].formula(n, source)
            assert written.bits <= bounds["workspace"].formula(n, source)
        for d in ignored:
            for bad in ("", "x"):
                io = ReadFirstIO("0" * d + bad, expected=n)
                with pytest.raises(HaltError, match="no branch of Bleh function u"):
                    count_steps(_Machine(image, io), 1000)
                assert io.getvalue() == ""
