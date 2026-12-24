"""Bruijndejx's counted list: sizes and every row."""

import esolangs
from tests.support.generator_support import assert_halves_in_step

# Two interchangeable pairs over a triple: the pairs drop four answers.
_CLASSES = "0000000000010111" + "0001011101111111"


def test_interchangeable_inputs_drop_answers_from_a_list() -> None:
    """Majority of 12 is 84 chars; a lone ignored input's step is inline."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Bruijndejx", majority).source) == 84
    # Parity of inputs 0, 1 and 3 ignores input 2.
    for table, step in (("1100001100111100", "[[0 0 0?:.1]]"), (_CLASSES, "[[[[4]]]]")):
        n = len(table).bit_length() - 1
        artifact = esolangs.generate("Bruijndejx", table)
        assert step in artifact.source
        for r in range(1 << n):
            bits = [r >> (n - 1 - j) & 1 for j in range(n)]
            assert artifact.evaluate(bits).answer == table[r]


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Bruijndejx", 144)
