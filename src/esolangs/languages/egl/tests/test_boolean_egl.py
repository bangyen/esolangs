"""The mirrored-rows route answers every row and never mirrors onto itself."""

import random

import pytest

from esolangs.generation.projection import input_weights
from esolangs.languages.egl import generator
from esolangs.languages.egl.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO


def _answers(program: str, n: int) -> list[str]:
    """Run every row, requiring every input read."""
    found = []
    for row in range(1 << n):
        io = ScriptedIO(f"{row:0{n}b}")
        machine = _Machine(program, io)
        while not machine.halted:
            machine.step()
        assert machine._input_reads == n
        found.append(io.getvalue())
    return found


@pytest.mark.parametrize("levels", range(1, generator._MIRRORED + 1))
def test_every_mirror_has_two_rows_off_row_zero(levels: int) -> None:
    """Each guard's ``K - r`` keeps every reachable row in 1..height-1, apart."""
    height, start, first, ks = generator._mirrors(levels)
    reached = {start}
    for k in ks:
        for row in reached:
            assert 0 < row < height
            assert 0 < k - row < height
            assert k - row != row
        reached |= {k - row for row in reached}
    assert sorted(reached) == list(range(first, first + (1 << levels)))


@pytest.mark.medium
@pytest.mark.parametrize(
    "table",
    [
        "0110",
        "01101000",
        *(f"{random.Random(n).getrandbits(1 << n):0{1 << n}b}" for n in (4, 5)),
    ],
)
def test_mirrored_rows_answer_every_row(table: str) -> None:
    n = len(table).bit_length() - 1
    program = generator._mirrored(input_weights(table, n))
    assert program is not None
    assert "x(-_" in program
    assert "".join(_answers(program, n)) == table


@pytest.mark.medium
def test_a_mirrored_table_with_an_ignored_input_reads_it() -> None:
    table = "".join(bit * 2 for bit in "0110100111010010")
    program = generator._mirrored(input_weights(table, 5))
    assert program is not None
    assert "".join(_answers(program, 5)) == table


@pytest.mark.medium
def test_inputs_past_six_walk_right_before_the_mirrors() -> None:
    """At n=9 two inputs walk over four columns; sampled rows still answer."""
    table = f"{random.Random(9).getrandbits(512):0512b}"
    program = generator._mirrored(input_weights(table, 9))
    assert program is not None
    assert program.startswith("9,")  # a spare column for the last read
    for row in (0, 1, 2, 129, 255, 256, 341, 511):
        io = ScriptedIO(f"{row:09b}")
        machine = _Machine(program, io)
        while not machine.halted:
            machine.step()
        assert (io.getvalue(), machine._input_reads) == (table[row], 9)
