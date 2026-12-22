"""Witnesses for Lorry's resource bounds."""

from esolangs.languages.lorry.generator import _gray, _widths


def swinging_levels(n: int) -> str:
    """Move every digit by eight levels, the most, between chunks.

    The last chunk is one level off, which keeps every input essential.
    """
    bits, digits = _widths(n)
    chunks = 1 << (n - bits)
    return "".join(
        str(_gray(digit + 8 * (chunk & 1) + (chunk == chunks - 1)) >> bit & 1)
        for chunk in range(chunks)
        for digit in range(digits)
        for bit in range(4)
    )
