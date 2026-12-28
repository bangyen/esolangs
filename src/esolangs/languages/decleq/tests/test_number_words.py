"""Number words answer past ignored inputs and leave the input after their own."""

import random

import pytest

from esolangs.languages.decleq.generator import _loop_words, _WordLookup
from esolangs.languages.decleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import measure_run


@pytest.mark.slow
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


# 3.99 s in weekly costs (run 52408973100), past fast.
@pytest.mark.medium
def test_loop_words_read_past_ignored_row_inputs() -> None:
    """Input 0 ignored, three loop-read word inputs, row inputs with two ignored."""
    rng = random.Random(7)
    n = 7
    table = f"{rng.getrandbits(1 << n):0{1 << n}b}"
    inputs = [1, 2, 3, 5, 6, 8, 9]
    source = _loop_words(table, n + 3, inputs)
    assert source is not None
    limit = 3 * 2**16 + 3 * 2**3 + 60 * (n + 3)
    for row in [0, 127, *rng.sample(range(1, 127), 2)]:
        bits = f"{row:0{n}b}"
        ignored = "01"[row & 1]
        line = ignored + bits[:3] + ignored + bits[3:5] + ignored + bits[5:]
        io = ScriptedIO(line + "Q")
        machine = _Machine(source, io)
        commands, _ = measure_run(machine, limit=limit)
        assert machine.halted
        assert commands <= limit
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("Q")


def test_loop_words_need_the_first_inputs() -> None:
    """The loop reads inputs s..s+k-1, s <= 1: other word inputs decline."""
    assert _loop_words("01" * 16, 7, [2, 3, 4, 5, 6]) is None
    assert _loop_words("01" * 32, 7, [0, 2, 3, 4, 5, 6]) is None
