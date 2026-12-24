"""Subleq generator tests."""

from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.branch_decoder import hoisted_tree
from esolangs.languages.subleq import generator as subleq_module
from esolangs.languages.subleq.generator import subleq
from esolangs.languages.subleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from tests.proofs._packed_subtract import bit_witness, numbered_table
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import assert_falloff, assert_oisc_constants, count_steps
from tests.support.packed_decoder import packed_decoder


def _execute_count(program: str, text: str) -> tuple[str, int, int]:
    io = ScriptedIO(text + "extra")
    machine = _Machine(program, io)
    steps = count_steps(machine, 1_999_999)
    return io.getvalue(), io.position(), steps


@pytest.mark.parametrize("n", [1, 3, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_once_and_falls_off_after_output(n: int, bit: str) -> None:
    if n == 1 and bit == "0":
        assert_oisc_constants("Subleq")
    table = bit * (1 << n)
    for width in (None, 1, 20):
        program = esolangs.generate("Subleq", table, width=width).source
        for row in range(1 << n):
            assert_falloff(_Machine, str(program), n, bit, row, n + 1)


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3])
def test_public_candidate_computes_every_small_table(n) -> None:
    if n == 1:
        _check_io_targets()
    for value in range(1 << (1 << n)):
        table = f"{value:0{1 << n}b}"
        public = subleq(table)
        assert len(public) <= len(packed_decoder(table, direct=True))
        for row, bit in enumerate(table):
            output, reads, steps = _execute_count(public, f"{row:0{n}b}")
            assert (output, reads) == (bit, n)
            assert steps <= 5 * n + 3


@pytest.mark.medium
def test_shared_parity_uses_direct_jumps_at_sixteen_inputs() -> None:
    """Parity ships the summed read; this pins the tree beneath it."""
    with (
        patch.object(subleq_module, "subleq_summed", return_value=None),
        patch.object(subleq_module, "_walks", return_value=[]),
    ):
        _shared_parity_tree()


def _shared_parity_tree() -> None:
    from tests.generators.generator_sections import named_table

    for query, rule in (
        ("hoisted_tree", "parity"),
        ("_packed_nonconstant", "random 1847"),
    ):
        assert_analysis_complement(
            "Subleq", query, named_table(10, rule), rows=(0, 1, 1023)
        )
    n = 16
    table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    program = subleq(table)
    assert len(program) == 576
    for row in (0, 1, 16, 255, 65535):
        output, reads, steps = _execute_count(program, f"{row:0{n}b}")
        assert (output, reads) == (table[row], n)
        assert steps <= 5 * n + 3


def _check_io_targets() -> None:
    for table in ("0110", "00110110", "0110" * 8):
        n = len(table).bit_length() - 1
        for program in (
            hoisted_tree(table, tuple(range(n)), direct=True),
            packed_decoder(table, direct=True),
        ):
            cells = list(map(int, program.split()))
            if cells[0] == 0:
                code, end = cells[2], len(cells)
            else:
                code = 0
                end = next(
                    i
                    for i in range(len(cells) - 4)
                    if cells[i : i + 5] == [0, 1, -1, -48, 48]
                )
            sites = [i for i in range(code, end, 3) if -1 in cells[i : i + 2]]
            assert len(sites) == n + (2 if code else 1)
            assert all(cells[i + 2] == 0 for i in sites)
            for row in range(1 << n):
                output, consumed, _ = _execute_count(program, f"{row:0{n}b}")
                assert (output, consumed) == (table[row], n)

    from tests.proofs._witnesses import _subleq_worst

    for n in (9, 10):
        table = _subleq_worst(n)
        program = packed_decoder(table, direct=True)
        k = (n - 1).bit_length()
        p = 1 << k
        row = 2 * p - 1
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(program, io)
        written = WrittenState(machine.workspace_snapshot())
        cap = 8 * n + 14 * p + 9
        assert count_steps(machine, cap, written=written) == cap
        assert io.getvalue() == table[row]
        assert io.reads == n


def test_numbered_blocks_answer() -> None:
    table = numbered_table(16)
    program = subleq(table)
    for row in (0, 16):
        assert _execute_count(program, f"{row:016b}")[0] == table[row]


@pytest.mark.parametrize("n", range(1, 10))
def test_square_popcount_bit_lookup(n: int) -> None:
    table = bit_witness(n)
    program = subleq(table)
    for row, bit in enumerate(table):
        output, reads, _steps = _execute_count(program, f"{row:0{n}b}")
        assert (output, reads) == (bit, n)


@pytest.mark.parametrize(
    ("name", "chars"),
    # Weighed against each other, before two ignored inputs, a state walk; the
    # last is a state walk too.
    [("less", 180), ("ones", 127), ("trailing", 113), ("fifth", 148), ("classes", 157)],
)
def test_inputs_weigh_against_each_other(name: str, chars: int) -> None:
    answer = {
        "less": lambda row: row >> 3 < row & 7,
        "ones": lambda row: (row >> 3).bit_count() > (row & 7).bit_count(),
        "trailing": lambda row: (row >> 4).bit_count() > (row >> 2 & 3).bit_count(),
        "fifth": lambda row: row % 5 == 0,
        "classes": lambda row: (
            (row >> 3).bit_count() % 2 == 0 and (row & 7).bit_count() % 2 == 0
        ),
    }[name]
    table = "".join(str(int(answer(row))) for row in range(64))
    program = subleq(table)
    assert len(program) == chars
    for row, bit in enumerate(table):
        output, reads, _ = _execute_count(program, f"{row:06b}")
        assert (output, reads) == (bit, 6)
