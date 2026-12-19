"""Named witnesses for the generated resource bounds."""

import random

from tests.support.witness_tables import parity as _parity

# n=8: a dense table whose shared-route workspace reaches the formula
# (4096 bits via the W term). Found by a random hunt (seed 20261206).
_WIDE_N8 = (
    "1010001010000110110011011000010101101001001101110101001000011100"
    "1000101011000000001001010000010110011110101001101001000001001010"
    "1000110010101101100000010110100101111000101111001000001101000010"
    "1000110100001001001000110001110010111101111100100101111111011010"
)


#: The four-row answers whose codes have five characters.
_LONG_CODES = ("0110", "1001", "0111", "1101", "0011")


def _longest(n: int) -> str:
    """No equal halves, and only long four-row codes: two-row leaves ship."""
    rng = random.Random(n)

    def build(height: int) -> str:
        if height == 2:
            return rng.choice(_LONG_CODES)
        left = right = build(height - 1)
        while right == left:
            right = build(height - 1)
        return left + right

    return build(n)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables: tuple[str, ...] = ()
    if n == 4:  # Climbed to the execution ceiling, 14.
        tables += ("1101010101011101",)
    if n == 8:
        tables += (_WIDE_N8,)
    if n >= 2:
        # Parity with row 1 flipped: not symmetric, still no equal halves.
        flipped = _parity(n)
        tables += (flipped[0] + "10"[int(flipped[1])] + flipped[2:], _longest(n))
    return tables
