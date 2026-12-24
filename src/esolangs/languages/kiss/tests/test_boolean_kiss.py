"""Tests for the Kiss Boolean generator."""

import pytest

import esolangs
from esolangs.languages.kiss.generator import _walk, lookup
from tests.support.evaluation import _evaluate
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


def _spread(rows: str, kept: list[int], n: int) -> str:
    """Return ``rows`` over the ``kept`` of ``n`` inputs."""
    return "".join(
        rows[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)] for row in range(1 << n)
    )


@pytest.mark.parametrize("kept", [[0, 1, 2, 3], [1, 2, 4], [0, 3, 5]])
def test_one_term_repeats_for_every_input(kept: list[int]) -> None:
    """Ignored inputs, first, last or between, are read and keep the state."""
    rows = "".join(
        str(int("11" in f"{x:0{len(kept)}b}")) for x in range(1 << len(kept))
    )
    table = _spread(rows, kept, 6)
    program = _walk(table)
    assert program is not None
    assert _evaluate("Kiss", program, inputs=6) == table


@pytest.mark.parametrize("kept", [[0, 1, 2, 3, 4, 5], [1, 2, 4], [0, 3, 5]])
def test_stored_entries_are_absorbed_by_halves(kept: list[int]) -> None:
    table = _spread(dense(len(kept)), kept, 6)
    assert _evaluate("Kiss", lookup(table), inputs=6) == table


def test_each_construction_ships() -> None:
    """Adjacent ones walk at n=12, a dense table is stored and a small one a tree."""
    adjacent = "".join(str(int("11" in f"{row:012b}")) for row in range(1 << 12))
    assert len(esolangs.generate("Kiss", adjacent).source) == 317
    assert len(esolangs.generate("Kiss", dense(10)).source) == 1295
    assert esolangs.generate("Kiss", "0111").source.replace("\n", "") == (
        "S(S(KK)(SK))(S(SK)(SK))"
    )
