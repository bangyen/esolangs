"""The packed lookup answers every row and leaves the input after its own."""

import random

import pytest

from esolangs.languages.decleq.interpreter import _Machine
from esolangs.languages.decleq.lookup import Lookup
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import measure_run


@pytest.mark.medium
@pytest.mark.parametrize("words", [4, 8])
@pytest.mark.parametrize("n", [4, 5, 6, 8, 10])
def test_packed_lookup_reads_past_ignored_inputs(n: int, words: int) -> None:
    """Inputs 1 and ``n`` of ``n + 2`` are ignored; O(n) commands."""
    rng = random.Random(n)
    table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    inputs = [0, *range(2, n), n + 1]
    source = Lookup(n + 2, inputs, words).emit(table)
    for row in range(1 << n) if n < 8 else rng.sample(range(1 << n), 60):
        for ignored in "01":
            bits = f"{row:0{n}b}"
            line = bits[0] + ignored + bits[1:-1] + ignored + bits[-1]
            io = ScriptedIO(line + "Q")
            machine = _Machine(source, io)
            commands, _ = measure_run(machine, limit=30 * (n + 2))
            assert machine.halted
            assert commands <= 30 * (n + 2)
            assert io.getvalue() == table[row]
            assert io.input_char() == ord("Q")


def test_one_word_is_fetched_before_any_guard() -> None:
    source = Lookup(65, range(4), 8).emit("1111011111110111")
    io = ScriptedIO("0" * 65)
    machine = _Machine(source, io)
    measure_run(machine, limit=128)
    assert machine.halted
    assert io.getvalue() == "1"
