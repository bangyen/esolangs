"""The packed lookup by itself, whatever the default race ships."""

import random

import pytest

from esolangs.languages.container.generator import _packed_program, input_weights
from esolangs.languages.container.interpreter import _Machine
from tests.support.event_io import ReadFirstIO, count_steps


@pytest.mark.parametrize("n", [2, 3, 5, 8, 11])
@pytest.mark.parametrize("ignored", [None, 0, 1, -1])
def test_packed_lookup_reads_every_input(n: int, ignored: int | None) -> None:
    rng = random.Random(1847 * n)
    table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    if ignored is not None:
        bit = 1 << (n - 1 - ignored if ignored >= 0 else 0)
        table = "".join(table[row & ~bit] for row in range(1 << n))
    program = _packed_program(n, *input_weights(table, n))
    if program is None:
        assert n - (ignored is not None) < 3
        return
    # The last row fills both counters.
    for row in {0, (1 << n) - 1, *rng.sample(range(1 << n), min(6, 1 << n))}:
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        count_steps(_Machine(program.splitlines(), io), 10_000)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
