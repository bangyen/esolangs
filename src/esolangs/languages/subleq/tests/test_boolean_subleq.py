"""Subleq generator tests."""

import pytest

from esolangs.generation.bit_lookup import bit_lookup, pair_lookup
from esolangs.languages.subleq.generator import subleq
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
