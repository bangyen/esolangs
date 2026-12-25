"""OwO's counted index: sizes and every row."""

import esolangs

# Two interchangeable pairs over a triple: the pairs weigh four.
_CLASSES = "0000000000010111" + "0001011101111111"


def test_interchangeable_inputs_index_by_their_sum() -> None:
    """Majority of 12 is 1,340 chars, not the 16,637 of 1,024 chunks."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("OwO", majority).source) == 1340
    # One or two of inputs 0, 2 and 4 of 5: the others are read and dropped.
    skipped = "".join("0110"[(r & 0b10101).bit_count()] for r in range(32))
    for table in (skipped, _CLASSES):
        artifact = esolangs.generate("OwO", table)
        for r in range(32):
            bits = [r >> (4 - j) & 1 for j in range(5)]
            assert artifact.evaluate(bits).answer == table[r]
    assert len(esolangs.generate("OwO", _CLASSES).source) == 745
