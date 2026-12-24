"""Globe Boolean generator: the count-halving route."""

import esolangs
from tests.support.generator_support import assert_two_classes_of_six


def test_a_symmetric_table_halves_its_count_and_answers() -> None:
    """Majority of 12 is 179 chars; ``C`` brackets the ignored inputs."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Globe", majority).source) == 179
    # One, two or five of inputs 0, 1, 3, 4, 5, 6 and 8 of 9: every row.
    table = "".join("01100100"[(r & 0b110111101).bit_count()] for r in range(512))
    artifact = esolangs.generate("Globe", table)
    assert artifact.source.startswith("??C?C????C?C?XYYXXYXX I\nI0:S₂")
    for r in range(512):
        bits = [r >> (8 - j) & 1 for j in range(9)]
        assert artifact.evaluate(bits).answer == table[r]
    assert_two_classes_of_six("Globe", 283)
