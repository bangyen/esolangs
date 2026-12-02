"""Line workspace witnesses for the default layout."""

from itertools import permutations
from random import Random


def _nine_pixel_witness() -> str:
    """Keep five early child columns for joins. Delay ten arrivals to parent 15."""
    head = [(0, 1), (2, 3), (4, 5), (5, 4)]
    early = [pair for pair in permutations(range(5), 2) if pair not in head]
    pairs = head + early[:11] + [(child, 0) for child in range(6, 16)] + early[11:]
    # Expose all four two-bit children in the first two four-bit words.
    words = [6, 12, *(word for word in range(16) if word not in (6, 12))]
    return "".join(
        bit * 2 for pair in pairs for child in pair for bit in f"{words[child]:04b}"
    )


_PIXEL_DIGITS = ("0000", "0010", "0110", "1000", "1001", "1010", "1011", "1110")


def _large_pixel_witness(n: int) -> str:
    """Encode distinct equal-box words in first-appearance order from n=14."""
    width = 16
    while 3 * (width // 4) < n - width.bit_length():
        width *= 2
    # All eight four-bit blocks have the extremal two-fork box.
    digits = width // 4
    return "".join(
        bit * 2
        for word in range(1 << (n - width.bit_length()))
        for digit in f"{word:0{digits}o}"
        for bit in _PIXEL_DIGITS[int(digit)]
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Retain the loaded tree at small arity and the inline tree above it."""
    small = (
        "11",
        "1110",
        "11111001",
        "1111010010111110",
        "11100110001111100101010001000110",
    )
    if n <= len(small):
        return (small[n - 1],)
    if n == 6:
        return (
            f"{Random(1).getrandbits(64):064b}",
            "0011010011011000010101010000100101110000110000100100011001000111",
        )
    rows = 1 << n
    if n == 9:
        return (f"{Random(1).getrandbits(rows):0{rows}b}", _nine_pixel_witness())
    if n in (7, 8, 10, 11, 12, 13):
        # Distinct residuals keep the fold wide. Duplicating
        # each bit in the projected cases forces a final physical input drain.
        width = {7: 4, 13: 16}.get(n, 8)
        copies = 1 if n == 8 else 2
        residuals = range(rows // (copies * width))
        table = "".join(
            bit * copies for mask in residuals for bit in f"{mask:0{width}b}"
        )
        return (f"{Random(1).getrandbits(rows):0{rows}b}", table)
    if n == 14:
        return (f"{Random(1).getrandbits(rows):0{rows}b}", _large_pixel_witness(n))
    width = 1 << (n - 1).bit_length()
    count = rows // (4 * width)
    words = [f"{i:0{width}b}" for i in range(count)]
    first = "".join(word + word for word in words)
    second = "".join(word + words[(i + 1) % count] for i, word in enumerate(words))
    return (first + second, _large_pixel_witness(n))
