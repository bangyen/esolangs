"""Church numerals in the ``S`` and ``K`` combinators."""

from math import isqrt

#: The successor, ``S B``.
SUCCESSOR = "S(S(KS)K)"


def numeral(count: int, one: str) -> str:
    """Return the numeral ``count`` >= 1, given the identity ``one``.

    It is a power ``base**power``, spelled ``power base``, or one more than the
    last, whichever is shorter.
    """
    if count == 1:
        return one
    powers = [
        f"{numeral(power, one)}({numeral(base, one)})"
        for base in range(2, isqrt(count) + 1)
        for power in range(2, count.bit_length())
        if base**power == count
    ]
    return min([*powers, f"{SUCCESSOR}({numeral(count - 1, one)})"], key=len)
