"""Tables that attain Piet's area, step and written-bit maxima."""

from tests.proofs._witnesses import _seeded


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
