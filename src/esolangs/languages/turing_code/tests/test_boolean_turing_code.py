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


def test_a_symmetric_table_counts_in_its_state() -> None:
    """Majority of 12 is 252 chars, a state a count that matters."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Turing Code", majority).source) == 252
    top = "".join(str(int(r.bit_count() == 16)) for r in range(1 << 16))
    assert esolangs.generate("Turing Code", top).source.count("{") <= 17
    assert _states("".join(str(r.bit_count() & 1) for r in range(64))) == 2


def test_a_machine_walks_the_inputs() -> None:
    """Divisible by 5 in five states."""
    fifth = "".join(str(int(r % 5 == 0)) for r in range(1 << 12))
    assert len(esolangs.generate("Turing Code", fifth).source) == 196
    assert _states("".join(str(int(r % 5 == 0)) for r in range(64))) == 5


def test_an_ignored_input_waits_behind_a_skip_cell() -> None:
    """A random table of inputs 0, 2, 3, 5 and 7 of 8 marks the other three."""
    used = (0, 2, 3, 5, 7)
    drawn = f"{random.Random(5).getrandbits(32):032b}"
    table = "".join(
        drawn[sum((r >> (7 - i) & 1) << (4 - j) for j, i in enumerate(used))]
        for r in range(256)
    )
    with patch.object(generator, "_walk", return_value=None):
        assert _states(table) == 9
        assert esolangs.generate("Turing Code", table).source.count("3,?") == 3


def test_a_cell_packs_more_inputs_as_the_table_grows() -> None:
    """None at six inputs, one from seven, two from ten and three from fifteen."""
    depths = [generator._depth(m) for m in range(17)]
    assert depths == [0] * 7 + [1] * 3 + [2] * 5 + [3] * 2
