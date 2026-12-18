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


def _pixel_digit(digit: int) -> str:
    """Place a two-bit digit in the last rows of an eight-row block."""
    return f"{digit:08b}"


def _large_pixel_witness(n: int) -> str:
    """Encode distinct equal-box words in first-appearance order from n=14."""
    width = 8
    while width // 4 < n - (width.bit_length() - 1):
        width *= 2
    digits = width // 8
    return "".join(
        _pixel_digit(word >> shift & 3)
        for word in range(1 << (n - (width.bit_length() - 1)))
        for shift in range(2 * (digits - 1), -1, -2)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Exhaustive argmaxes through n=4 and the inline tree above it."""
    if n <= 4:
        # Step and workspace argmaxes over every table.
        steps = ("10", "1100", "11000000", "0000000000000100")[n - 1]
        bits = ("11", "0011", "00000011", "0000000011000011")[n - 1]
        return (steps, bits)
    if n == 5:
        return ("11100110001111100101010001000110",)
    if n == 6:
        # Duplicating a 5-input random table forces a single trailing drain (tail=1),
        # attaining n+8+bl(2n-1) = 18 workspace bits.
        tail = "".join(bit * 2 for bit in f"{Random(1).getrandbits(32):032b}")
        return (
            f"{Random(1).getrandbits(64):064b}",
            "0011010011011000010101010000100101110000110000100100011001000111",
            tail,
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
        if n == 8:
            # Duplicating a 7-input random table forces tail=1, attaining 20 bits.
            tail = "".join(bit * 2 for bit in f"{Random(1).getrandbits(128):0128b}")
            return (f"{Random(1).getrandbits(rows):0{rows}b}", table, tail)
        return (f"{Random(1).getrandbits(rows):0{rows}b}", table)
    if n in (14, 15):
        return (f"{Random(1).getrandbits(rows):0{rows}b}", _large_pixel_witness(n))
    width = 1 << (n - 1).bit_length()
    count = rows // (4 * width)
    words = [f"{i:0{width}b}" for i in range(count)]
    first = "".join(word + word for word in words)
    second = "".join(word + words[(i + 1) % count] for i, word in enumerate(words))
    return (first + second, _large_pixel_witness(n))
