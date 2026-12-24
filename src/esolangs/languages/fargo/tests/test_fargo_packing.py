"""Packed Fargo coefficients, word work, and executed layout scaling."""

import random
import sys
from types import FrameType

import pytest

import esolangs
from esolangs.generation.anf import anf_coefficients
from esolangs.generation.wrap import balance_score
from esolangs.languages.fargo.generator import _arm_expression, fargo
from esolangs.languages.fargo.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.witness_tables import nested_dense


def _scalar_coefficients(table: str) -> list[int]:
    values = [int(bit) for bit in table]
    stride = 1
    while stride < len(values):
        for start in range(0, len(values), stride * 2):
            for offset in range(start, start + stride):
                values[offset + stride] ^= values[offset]
        stride *= 2
    return values


def test_packed_coefficients_match_elementwise_transform() -> None:
    """Every table to three inputs, then one either side of each word width."""
    tables = [f"{v:0{1 << n}b}" for n in range(4) for v in range(1 << (1 << n))]
    for n in (4, 7, 8, 9, 15, 16, 17):
        rng = random.Random(20260929 + n)
        tables.append(f"{rng.getrandbits(1 << n):0{1 << n}b}")
    for table in tables:
        same = anf_coefficients(table) == tuple(_scalar_coefficients(table))
        assert same, table[:300]


@pytest.mark.medium
@pytest.mark.parametrize("n", [6, 7, 8, 9, 15, 16, 17])
def test_packed_arm_word_work_and_execution(n: int) -> None:
    """Word visits stay bounded per row; dense inputs are positive controls."""
    table = nested_dense(n)
    coefficients = anf_coefficients(table)
    visits = 0

    def profile(frame: FrameType, event: str, _arg: object) -> None:
        nonlocal visits
        if (
            event == "call"
            and frame.f_code.co_name == "count"
            and frame.f_code.co_filename == _arm_expression.__code__.co_filename
        ):
            visits += 1

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        expression = _arm_expression(table, coefficients, n, tuple(range(n)))
    finally:
        sys.setprofile(previous)
    assert len(table) // 4 <= visits <= 12 * len(table)
    row = (1 << n) // 3
    io = ScriptedIO(str(row))
    run(f"% 0 {expression}\n$\n", io)
    assert io.getvalue() == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("width", [None, 1])
def test_packed_layout_scaling_executes(width: int | None) -> None:
    """Measure rendered text past the bounded route and execute every build."""
    sizes = []
    for n in (8, 10, 12):
        table = nested_dense(n)
        program = fargo(table, width=width)
        sizes.append(len(program))
        for row in (0, (1 << n) // 3, (1 << n) - 1):
            io = ScriptedIO(str(row))
            run(program, io)
            assert io.getvalue() == table[row]
    assert sizes[1] - sizes[0] > 0
    assert (sizes[2] - sizes[1]) / (sizes[1] - sizes[0]) <= 4.4


def test_narrow_packed_constants_consume_input() -> None:
    for bit in "01":
        program = fargo(bit * 64, width=1)
        io = ScriptedIO("63")
        run(program, io)
        assert io.getvalue() == bit
        assert io.reads == 1


@pytest.mark.medium
def test_balance_unshared_packing_squares_random_n12() -> None:
    """Shared one-line definitions floor the line count at 2H > side; the
    unshared walk trades characters for squareness: (side, length, width)."""
    rng = random.Random(12)
    table = "".join(rng.choice("01") for _ in range(4096))
    program = str(esolangs.generate("fargo", table, balance=True).source)
    assert balance_score(program) == (256, 20187, 256)
