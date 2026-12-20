"""Witnesses for Lorry's resource bounds."""

from esolangs.languages.lorry.generator import _gray, _widths
from tests.support.witness_tables import parity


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


def resource_tables(n: int) -> tuple[str, ...]:
    """1010...1011: every input essential, a 1 first and a change at every
    index but the last, the most a table reading all its inputs allows
    (a change at every index reads only the last input).  Row 11...1
    maximises the Horner prefix.  At n = 7 a constant half complements an
    input through one more depot, the most written bits."""
    if n == 1:
        return ("10",)
    tables = ("10" * ((1 << (n - 1)) - 1) + "11",)
    if n >= 9:
        return (*tables, swinging_levels(n))
    return (*tables, "0" * 64 + parity(6)) if n == 7 else tables
