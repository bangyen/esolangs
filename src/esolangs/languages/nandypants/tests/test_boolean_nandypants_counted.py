"""Nandypants' counted route: sizes and every row."""

import esolangs

# Two interchangeable pairs over a triple: the pairs step four answers.
_CLASSES = "0000000000010111" + "0001011101111111"


def test_interchangeable_inputs_step_along_a_row_of_answers() -> None:
    """Majority of 12 is 220 chars; an ignored input is eight reads."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(esolangs.generate("Nandypants", majority).source) == 220
    # Parity of inputs 0, 1 and 2 ignores input 3.
    for table, text in (
        ("1100001100111100", "7}}7" + "/" * 15),
        (_CLASSES, "/3}}}}}}}}3"),
    ):
        n = len(table).bit_length() - 1
        artifact = esolangs.generate("Nandypants", table)
        assert text in artifact.source
        for r in range(1 << n):
            bits = [r >> (n - 1 - j) & 1 for j in range(n)]
            assert artifact.evaluate(bits).answer == table[r]
