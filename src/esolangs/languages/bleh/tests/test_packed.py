"""Packed lookup selection, native bit order and the finite proof cutoffs."""

import pytest

from checks.certification.resource_evidence import resource_bounds
from esolangs.exceptions import HaltError
from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.bleh.generator import _diagram, bleh
from esolangs.languages.bleh.interpreter import _Machine, _prepare_source
from esolangs.languages.bleh.packed import block_bits, packed_size
from esolangs.languages.bleh.tests.formulas import (
    diagram_terms,
    workspace_terms,
    workspace_witness,
)
from tests.proofs.test_scaling_formulas import check_exhaustive_size
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import measure_run


@pytest.mark.parametrize("n", [1, 2, 3, pytest.param(4, marks=pytest.mark.medium)])
def test_exhaustive_size(n: int) -> None:
    check_exhaustive_size("Bleh", n)


def test_witness_price_cutoffs() -> None:
    for n in range(8, 24):
        nodes = (1 << (n - saturated_residual_levels(n))) - 1
        assert 15 * nodes >= packed_size(n)
    for n in range(24, 64):
        assert 3 * packed_size(n) < 1 << n
    for n in range(6, 24):
        old = diagram_terms(n)
        assert workspace_terms(n, "")["W"] > 128 * n + old["V"] + old["K"]


def test_equal_size_keeps_the_faster_diagram() -> None:
    table = "10111100001110101111001111110010"
    diagram = _diagram(table, 5)
    assert len(diagram) == packed_size(5)
    assert bleh(table) == diagram


@pytest.mark.parametrize("n", [5, 6, 10, 12])
def test_packed_rows(n: int) -> None:
    table = workspace_witness(n)
    source = bleh(table)
    assert len(source) == packed_size(n)
    image = _prepare_source(source)
    peak = 863 if n == 5 else resource_bounds("Bleh")["workspace"].formula(n, source)
    width = 1 << block_bits(n)
    for row in range(1 << n) if n <= 6 else (0, 1, len(table) - width, len(table) - 1):
        bits = f"{row:0{n}b}"
        io = ReadFirstIO(bits + "!", expected=n)
        machine = _Machine(image, io)
        steps, written = measure_run(machine, limit=17 * n + 7)
        assert machine.halted
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
        assert steps == 15 * n + 7 + 2 * row.bit_count()
        assert written.bits <= peak
        if row == len(table) - width:
            assert written.bits == peak


def test_packed_validates_every_input() -> None:
    n = 6
    image = _prepare_source(bleh(workspace_witness(n)))

    for d in range(n):
        for bad in ("", "x"):
            io = ReadFirstIO("1" * d + bad, expected=n)
            machine = _Machine(image, io)
            with pytest.raises(HaltError, match="no branch of Bleh function v matches"):
                count_steps(machine, 17 * n + 7)
            assert io.getvalue() == ""


@pytest.mark.parametrize("ignored", [(0,), (3,), (7,), (0, 1, 7)])
def test_paired_reads_force_the_ignored_input_in_order(
    ignored: tuple[int, ...],
) -> None:
    n = 8
    keep = [d for d in range(n) if d not in ignored]
    inner = workspace_witness(len(keep))
    rows = (f"{row:08b}" for row in range(1 << n))
    table = "".join(inner[int("".join(bits[d] for d in keep), 2)] for bits in rows)
    source = bleh(table)
    assert "[_]" in source
    assert len(source) < packed_size(n)
    image = _prepare_source(source)
    cap = resource_bounds("Bleh")["workspace"].formula(n, source)
    for row in (0, 85, 170, 255):
        io = ReadFirstIO(f"{row:08b}!", expected=n)
        steps, written = measure_run(_Machine(image, io), limit=17 * n + 7)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
        assert steps <= 17 * n + 7
        assert written.bits <= cap
    for d in ignored:
        for bad in ("", "x"):
            io = ReadFirstIO("0" * d + bad, expected=n)
            with pytest.raises(HaltError, match="no branch of Bleh function v matches"):
                count_steps(_Machine(image, io), 17 * n + 7)
            assert io.getvalue() == ""
