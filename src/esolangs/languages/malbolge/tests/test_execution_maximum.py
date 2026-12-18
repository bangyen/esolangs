"""Attainment of the command ceiling for every supported input count."""

import pytest

from esolangs.languages.malbolge.generator import malbolge
from esolangs.languages.malbolge.interpreter import _Machine
from esolangs.languages.malbolge.proof_formulas import worst_execution_terms
from esolangs.languages.malbolge.tests.resource_witnesses import sparse_rows
from esolangs.runtime.io import ScriptedIO


def _commands(table: str, row: int, bound: int) -> int:
    n = len(table).bit_length() - 1
    io = ScriptedIO(f"{row:0{n}b}")
    machine = _Machine(malbolge(table), io)
    for count in range(1, bound + 1):
        machine.step()
        if machine.halted:
            assert io.reads == n
            assert not io.past_end
            assert io.getvalue() == table[row]
            return count
    pytest.fail(f"row {row} exceeded {bound} commands")


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 8, pytest.param(17, marks=pytest.mark.medium)])
def test_worst_execution(n: int) -> None:
    """The generator emits a table and row reaching each universal bound."""
    bound = worst_execution_terms(n, "")["M"]
    if n == 1:
        assert (
            max(_commands(f"{t:02b}", row, bound) for t in range(4) for row in (0, 1))
            == bound
        )
        return
    if n == 17:
        (case,) = sparse_rows(n)
        table, row = case.table, case.witness
    elif n == 2:
        table, row = "1110", 1
    else:
        table = "00011011" * (1 << (n - 3))
        # Through eight the low hubs put the n stub on the last row pair.
        row = 255 if n == 8 else 5 if n in (14, 16) else 1
    assert _commands(table, row, bound) == bound
