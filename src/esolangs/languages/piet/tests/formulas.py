"""Tables that attain Piet's area, step and written-bit maxima."""

from tests.proofs._witnesses import _seeded

#: The exhaustive maxima of the two-input and three-input tables.
_SMALL = {2: ("0110",), 3: ("00000111", "00000110")}


def lookup_witness(n: int, mixed: int) -> str:
    """Two fewer than half the pairs ``11``, the rest ``00``, pair ``mixed`` ``01``.

    Both polarities then take 7T/8 columns, the halves' order scattered so
    no subtable repeats (docs/proofs/piet-area.md).
    """
    count = 1 << (n - 1)
    weights = _seeded(n, 1)
    others = sorted((i for i in range(count) if i != mixed), key=weights.__getitem__)
    ones = set(others[: count // 2 - 2])
    return "".join(
        "01" if i == mixed else "11" if i in ones else "00" for i in range(count)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """The area and bit witness, then the step witness."""
    if n < 2:
        return ()
    if n in _SMALL:
        return _SMALL[n]
    return lookup_witness(n, 0), lookup_witness(n, (1 << (n - 1)) - 1)
