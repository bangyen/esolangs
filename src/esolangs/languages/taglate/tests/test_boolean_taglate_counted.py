"""Taglate's one-leaf counted route: sizes, its limit and every row."""

import random

import esolangs
from esolangs.languages.taglate.generator import _taglate_raw

# Two interchangeable pairs over a triple: the pairs weigh four.
_CLASSES = "0000000000010111" + "0001011101111111"


def test_interchangeable_inputs_shift_one_leaf_of_answers() -> None:
    """Majority of 12 is 85 chars: one leaf and a doubling an input."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Taglate", majority).source) == 85
    # One or two of inputs 0, 2 and 4 of 5: the others are read and dropped.
    skipped = "".join("0110"[(r & 0b10101).bit_count()] for r in range(32))
    for table, size in ((skipped, 38), (_CLASSES, 54)):
        artifact = esolangs.generate("Taglate", table)
        assert len(artifact.source) == size
        for r in range(32):
            bits = [r >> (4 - j) & 1 for j in range(5)]
            assert artifact.evaluate(bits).answer == table[r]
    # Seventeen counts do not fit a 16-bit cell.
    wide = "".join(str(r.bit_count() & 1) for r in range(1 << 16))
    assert len(_taglate_raw(wide)) > 200


def test_two_lookups_in_turn_ship_where_the_walk_is_too_wide() -> None:
    """A random table of five inputs xor one of nine passes 39 subtables."""
    draw = random.Random(3)
    first, second = ([draw.randrange(2) for _ in range(1 << k)] for k in (5, 9))
    table = "".join(str(first[r >> 9] ^ second[r & 511]) for r in range(1 << 14))
    artifact = esolangs.generate("Taglate", table)
    assert len(artifact.source) == 1755
    for r in draw.sample(range(1 << 14), 40):
        bits = [r >> (13 - j) & 1 for j in range(14)]
        assert artifact.evaluate(bits).answer == table[r]
