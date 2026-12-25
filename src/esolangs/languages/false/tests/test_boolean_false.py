"""false generator tests."""

import random

import pytest

from esolangs.languages.false import generator as boolean
from esolangs.languages.false.interpreter import run
from esolangs.runtime.io import ScriptedIO


def _holding(rows: set[int], n: int) -> str:
    return "".join("01"[row in rows] for row in range(1 << n))


def _listing(table: str, n: int) -> str:
    program = boolean._listed(table, boolean._index(n, list(range(n))))
    assert program is not None
    return program


def test_a_listed_product_never_wraps_to_zero() -> None:
    """The index of row 48 of twelve inputs is 3 * 2**16, and so is its gap."""
    table = _holding({48, 1072}, 12)
    for row in (0, 47, 48, 49, 1072, 4095):
        io = ScriptedIO(f"{row:012b}")
        run(_listing(table, 12), io)
        assert io.getvalue() == table[row], row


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
