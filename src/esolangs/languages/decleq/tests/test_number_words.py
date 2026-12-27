"""Number words answer past ignored inputs and leave the input after their own."""

import random

import pytest

from esolangs.languages.decleq.generator import _WordLookup
from esolangs.languages.decleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import measure_run


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 8])
def test_number_words_read_past_ignored_inputs(n: int) -> None:
    """Inputs 1 and ``n`` of ``n + 2`` are ignored; a word counts down in a constant."""
    rng = random.Random(n)
    table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    inputs = [0, *range(2, n), n + 1]
    source = _WordLookup(n + 2, inputs).emit(table)
    limit = 3 * 2**16 + 60 * (n + 2)
    for row in rng.sample(range(1 << n), 12):
        for ignored in "01":
            bits = f"{row:0{n}b}"
            line = bits[0] + ignored + bits[1:-1] + ignored + bits[-1]
            io = ScriptedIO(line + "Q")
            machine = _Machine(source, io)
            commands, _ = measure_run(machine, limit=limit)
            assert machine.halted
            assert commands <= limit
            assert io.getvalue() == table[row]
            assert io.input_char() == ord("Q")
