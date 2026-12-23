"""Smu's counted route: sizes and every row."""

import esolangs


def test_a_symmetric_table_drops_one_answer_a_set_input() -> None:
    """Majority of 12 is 159 chars; ignored inputs run eight skips."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Smu", majority).source) == 159
    # One, two or five of inputs 1, 2, 4, 5, 6 and 7 of 9: every row.
    table = "".join("0110010"[(r & 0b011011110).bit_count()] for r in range(512))
    artifact = esolangs.generate("Smu", table)
    assert "(|++||+|)(=)=(())=(|)(||)+()" in artifact.source
    for r in range(512):
        bits = [r >> (8 - j) & 1 for j in range(9)]
        assert artifact.evaluate(bits).answer == table[r]
