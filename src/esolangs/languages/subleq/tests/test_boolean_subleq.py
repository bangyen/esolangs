"""Subleq generator tests."""

import pytest

import esolangs
from esolangs.generation.bit_lookup import bit_lookup, pair_lookup
from esolangs.languages.subleq.generator import subleq
from esolangs.languages.subleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.proofs._packed_subtract import bit_witness, numbered_table
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import assert_falloff, assert_oisc_constants, count_steps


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
        for row, bit in enumerate(table):
            output, reads, steps = _execute_count(public, f"{row:0{n}b}")
            assert (output, reads) == (bit, n)
            assert steps <= 8 * n + 3


def test_the_analyses_decide_every_answer() -> None:
    """Complementing a route's table complements each answer it prints."""
    from tests.generators.generator_sections import named_table

    table = named_table(10, "random 1847")
    assert_analysis_complement("Subleq", "input_weights", table, rows=(0, 1, 1023))


def _check_io_targets() -> None:
    for table in ("0110", "00110110", "0110" * 8):
        n = len(table).bit_length() - 1
        weights = [1 << i for i in reversed(range(n))]
        for build in (bit_lookup, pair_lookup):
            program = build(weights, table, direct=True)
            cells = list(map(int, program.split()))
            halt = max(
                i
                for i in range(cells[2], len(cells) - 2, 3)
                if cells[i : i + 3] == [0, 0, -1]
            )
            sites = [i for i in range(cells[2], halt, 3) if -1 in cells[i : i + 2]]
            assert len(sites) == n + 1
            assert all(cells[i + 2] == 0 for i in sites)
            for row in range(1 << n):
                output, consumed, _ = _execute_count(program, f"{row:0{n}b}")
                assert (output, consumed) == (table[row], n)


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
