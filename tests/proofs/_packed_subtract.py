"""Packed Subleq and S*bleq numbered-block and bit-lookup witnesses."""

from decimal import Decimal
from functools import cache


@cache
def _chunk_shift(m: int) -> int:
    """Return ``k``: a chunk packs ``2^k`` rows of a table over ``m`` inputs.

    The smallest power of two >= ``m``, doubled once or twice where the chunks
    saved outweigh the longer power table; more would not keep steps O(m).
    """
    least = (m - 1).bit_length() if m > 1 else 0

    def chars(k: int) -> int:
        # A literal is a minus sign, its digits and a separator.
        def literal(bits: int) -> int:
            return 2 + Decimal((1 << bits) - 1).adjusted() + 1

        powers = sum(literal(bits) for bits in range(1, (1 << k) + 1))
        return (1 << (m - k)) * literal(1 << k) + powers

    return min(range(least, min(least + 2, m) + 1), key=chars)


def forced_ones(n: int) -> int:
    """Minimum high bits fixing a full chunk's widest decimal spelling."""
    p = 1 << _chunk_shift(n)
    size = 1 << p
    return p + 1 - (size - 10 ** Decimal(size).adjusted()).bit_length()


def block_width(n: int) -> int:
    """Smallest dyadic block with room for the tags, index and terminal zero."""
    p = 1 << _chunk_shift(n)
    forced = forced_ones(n)
    for shift in range(2, n):
        width = 1 << shift
        quarter = width // 4
        bits = (n - shift + 3) // 4
        if bits + 3 <= quarter - forced and width > forced:
            assert quarter <= p - forced
            return width
    raise ValueError("no numbered block at this arity")


def numbered_block(n: int, index: int, width: int) -> str:
    """One aligned block of the numbered-block witness."""
    p = 1 << _chunk_shift(n)
    size = 1 << n
    blocks = size // width
    forced = forced_ones(n)
    quarter = width // 4
    bits = ((blocks - 1).bit_length() + 3) // 4
    start = index * width
    if index == blocks - 1:
        zero = next(i for i in range(width) if (start + i) % p >= forced)
        return "1" * zero + "0" + "1" * (width - zero - 1)

    middle = blocks // 32 <= index < blocks - blocks // 32
    parts = []
    for part in range(4):
        tag = 4 * middle + part
        payload = ((index >> (bits * part)) % (1 << bits)) * 8 + tag
        raw = payload << forced
        mask = 0
        for i in range(quarter):
            if (start + quarter * part + i) % p < forced:
                mask |= (1 ^ ((raw >> i) & 1)) << (i % forced)
        parts.append(
            "".join(
                str(((raw >> i) ^ (mask >> (i % forced))) & 1) for i in range(quarter)
            )
        )
    return "".join(parts)


def numbered_table(n: int) -> str:
    """Materialize the numbered-block witness at an executable arity."""
    width = block_width(n)
    return "".join(numbered_block(n, j, width) for j in range((1 << n) // width))


def bit_witness(n: int) -> str:
    """Square-popcount parity attains the bit-table ceiling at every small arity."""
    return "".join(str((row * row).bit_count() % 2) for row in range(1 << n))
