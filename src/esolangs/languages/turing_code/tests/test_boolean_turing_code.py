"""Turing Code Boolean generator: the head walks the inputs, the state answers."""

import random
from unittest.mock import patch

import esolangs
from esolangs.languages.turing_code import generator


def _states(table: str) -> int:
    """Return the shipped program's states, after checking every row."""
    n = len(table).bit_length() - 1
    artifact = esolangs.generate("Turing Code", table)
    for r in range(1 << n):
        bits = [r >> (n - 1 - j) & 1 for j in range(n)]
        assert artifact.evaluate(bits).answer == table[r]
    return artifact.source.count("{")


def test_an_ignored_input_waits_behind_a_skip_cell() -> None:
    """A random table of inputs 0, 2, 3, 5 and 7 of 8 marks the other three."""
    used = (0, 2, 3, 5, 7)
    drawn = f"{random.Random(5).getrandbits(32):032b}"
    table = "".join(
        drawn[sum((r >> (7 - i) & 1) << (4 - j) for j, i in enumerate(used))]
        for r in range(256)
    )
    with patch.object(generator, "_walk", return_value=None):
        # The table first: B, S, K, D and C.
        assert _states(table) == 5
        assert esolangs.generate("Turing Code", table).source.count("3,?") == 3
        with patch.object(generator, "_table_first", generator._looked_up):
            assert _states(table) == 9
            assert esolangs.generate("Turing Code", table).source.count("3,?") == 3
