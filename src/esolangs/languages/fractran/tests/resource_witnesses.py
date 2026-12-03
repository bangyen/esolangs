"""Distinct aligned subtables with maximal-width packed literals."""

from math import gcd

from esolangs.languages.fractran.packed import bank_width


def tag_shape(n: int) -> tuple[int, int, int, int]:
    """Fit the doubled residue, the quotient and one spare bit per block."""
    width = bank_width(n)
    size = 1
    while True:
        count = (1 << n) // size
        period = width // gcd(size, width)
        prefix = (period - 1).bit_length()
        suffix = ((count - 1) // period).bit_length()
        flags = (size + width - 1) // width
        if size >= 2 * prefix + suffix + flags + 1:
            return size, period, prefix, suffix
        size *= 2


def tagged_table(n: int) -> str:
    width = bank_width(n)
    size, period, prefix, suffix = tag_shape(n)
    table = bytearray(b"0" * (1 << n))
    for lo in range(0, len(table), size):
        quotient, residue = divmod(lo // size, period)
        for bit in range(prefix):
            if residue >> bit & 1:
                table[lo + 2 * bit : lo + 2 * bit + 2] = b"11"
        free = [i for i in range(2 * prefix, size) if (lo + i + 1) % width]
        for bit, pos in enumerate(free[:suffix]):
            if quotient >> bit & 1:
                table[lo + pos] = 49
        if lo == 0 and (size // width) % 2 == 0:
            table[free[-1]] = 49  # Odd weight makes every suffix input essential.
    for end in range(width - 1, len(table), width):
        table[end] = 49
    if tail := len(table) % width:
        table[-tail:] = b"1" * tail
    return table.decode()


def resource_tables(n: int) -> tuple[str, ...]:
    if n < 5:
        return (("01", "0110", "00010110", "0001010001101001")[n - 1],)
    return (tagged_table(n),)
