"""Tests for the Kiss Boolean generator."""

import pytest

import esolangs
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import assert_every_row, constant_programs
from tests.support.witness_tables import SMALL_TABLES as TABLES
from tests.support.witness_tables import dense


@pytest.mark.medium
def test_every_row_prints_its_answer() -> None:
    """Each row's stdin is what the registry's BooleanContract encodes."""
    for table in (*TABLES, "00010111", "01101001", "11101000"):
        if table == "00":
            _check_constants()
        assert_every_row("Kiss", table)


def _check_constants() -> None:
    from esolangs.languages.kiss.interpreter import _Machine

    for n, bit, options, program in constant_programs("Kiss", range(1, 13)):
        if not options:
            assert len(program) == 9 * n
        peak_steps = 0
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Kiss", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            steps = count_steps(machine, 999)
            assert io.getvalue().strip() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps <= 4 * n - 1
                peak_steps = max(peak_steps, steps)
        if not options:
            assert peak_steps == 4 * n - 1


def test_each_construction_ships() -> None:
    """Adjacent ones walk at n=12, a dense table is stored and a small one a tree."""
    adjacent = "".join(str(int("11" in f"{row:012b}")) for row in range(1 << 12))
    assert len(esolangs.generate("Kiss", adjacent).source) == 317
    assert len(esolangs.generate("Kiss", dense(10)).source) == 1295
    assert esolangs.generate("Kiss", "0111").source.replace("\n", "") == (
        "S(S(KK)(SK))(S(SK)(SK))"
    )
