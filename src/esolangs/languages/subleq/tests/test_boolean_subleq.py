"""Subleq generator tests."""

import pytest

from esolangs.generation.bit_lookup import bit_lookup
from esolangs.languages.subleq.generator import _packed, subleq
from esolangs.languages.subleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import count_steps


def _execute_count(program: str, text: str) -> tuple[str, int, int]:
    io = ScriptedIO(text + "extra")
    machine = _Machine(program, io)
    steps = count_steps(machine, 1_999_999)
    return io.getvalue(), io.position(), steps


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


def test_packed_rows_answer() -> None:
    """The row number ends 48 past a power of two, so chunks start 16 rows in."""
    for table in ("0110100110010111" * 4, "1" + "0" * 63, "0" * 63 + "1", "1" * 64):
        program = _packed([32, 16, 8, 4, 2, 1], table)
        for row, bit in enumerate(table):
            assert _execute_count(program, f"{row:06b}")[:2] == (bit, 6)


def test_packed_rows_step_over_ignored_inputs() -> None:
    table = "0110100110010111" * 4
    for weights in ([0, 0, 32, 0, 16, 8, 0, 0, 0, 4, 2, 1, 0], [32, 16, 0, 8, 4, 2, 1]):
        program = _packed(weights, table)
        for row, bit in enumerate(table):
            for filler in "01":
                bits = iter(f"{row:06b}")
                text = "".join(next(bits) if weight else filler for weight in weights)
                assert _execute_count(program, text)[:2] == (bit, len(weights))


def _check_io_targets() -> None:
    for table in ("0110", "00110110", "0110" * 8):
        n = len(table).bit_length() - 1
        weights = [1 << i for i in reversed(range(n))]
        program = bit_lookup(weights, table, direct=True)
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
