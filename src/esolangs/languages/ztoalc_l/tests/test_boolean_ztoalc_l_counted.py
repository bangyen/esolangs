"""ZTOALC L's counted first stage: sizes and every row."""

import pytest

import esolangs


def _symmetric(profile: str, mask: int) -> str:
    n = mask.bit_length()
    return "".join(profile[(r & mask).bit_count()] for r in range(1 << n))


@pytest.mark.medium
def test_interchangeable_prefix_inputs_sweep_a_row_a_sum() -> None:
    """Majority of 12 is 35,786 chars: thirteen rows at most, not 2^(n - m)."""
    assert (
        len(esolangs.generate("ZTOALC L", _symmetric("0" * 7 + "1" * 6, 4095)).source)
        == 35786
    )
    # Symmetric in the first five of six; the last is read as a bit.
    mixed = "".join(str(((r >> 1).bit_count() >= 3) ^ (r & 1)) for r in range(64))
    for table in (_symmetric("0110101", 63), mixed):
        artifact = esolangs.generate("ZTOALC L", table)
        # Stage 2 alone still doubles.
        assert artifact.source.count("x += x") == 1
        for r in range(64):
            bits = [r >> (5 - j) & 1 for j in range(6)]
            assert artifact.evaluate(bits).answer == table[r]
