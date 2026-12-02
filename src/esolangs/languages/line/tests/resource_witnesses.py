"""Line workspace witnesses for the default layout."""

from random import Random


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
    if n in (7, 8, 10):
        # Distinct four- or eight-bit residuals keep the fold wide. Duplicating
        # each bit at seven and ten forces a final physical input drain.
        width = 4 if n == 7 else 8
        copies = 1 if n == 8 else 2
        residuals = range(rows // (copies * width))
        table = "".join(
            bit * copies for mask in residuals for bit in f"{mask:0{width}b}"
        )
        return (f"{Random(1).getrandbits(rows):0{rows}b}", table)
    if n <= 14:
        return (f"{Random(1).getrandbits(rows):0{rows}b}",)
    width = 1 << (n - 1).bit_length()
    count = rows // (4 * width)
    words = [f"{i:0{width}b}" for i in range(count)]
    first = "".join(word + word for word in words)
    second = "".join(word + words[(i + 1) % count] for i, word in enumerate(words))
    return (first + second,)
