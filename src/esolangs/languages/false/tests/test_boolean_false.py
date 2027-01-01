"""false generator tests."""

import random

import pytest

from esolangs.languages.false import generator as boolean
from esolangs.languages.false.interpreter import run
from esolangs.runtime.io import ScriptedIO


@pytest.mark.medium
def test_a_chunk_is_picked_and_read_at_one_bit() -> None:
    """Ignored inputs at either end and inside are read and dropped."""
    picked = random.Random(3)
    for used in ((0,), (2, 3), (1, 2, 4, 5, 6), (0, 1, 2, 3, 4, 6), tuple(range(8))):
        n = 8
        inner = f"{picked.getrandbits(1 << len(used)):0{1 << len(used)}b}"
        if len(used) == 1:
            inner = "10"
        rows = [f"{row:0{n}b}" for row in range(1 << n)]
        program = boolean._chunked(inner, n, list(used))
        assert program is not None
        for row in rows:
            io = ScriptedIO(row)
            run(program, io)
            assert io.getvalue() == inner[int("".join(row[i] for i in used), 2)]
            assert io.reads == n


def test_an_input_past_the_alphabet_is_not_chunked() -> None:
    assert boolean._chunked("0110", 27, [0, 26]) is None


@pytest.mark.medium
def test_every_character_literal_is_ascii() -> None:
    """A ``'c`` past 127 is negative in Wouter's interpreter, where char is signed."""
    seeded = random.Random(1847)
    for n in (4, 6, 8, 10):
        table = format(seeded.getrandbits(1 << n), f"0{1 << n}b")
        program = boolean.false(table)
        assert max(map(ord, program)) < 128
        for row in seeded.sample(range(1 << n), 8):
            io = ScriptedIO(format(row, f"0{n}b"))
            run(program, io)
            assert io.getvalue() == table[row]
