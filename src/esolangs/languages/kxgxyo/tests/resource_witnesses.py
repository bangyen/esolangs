"""Witnesses for kxgxyo's exact resource bounds."""

# The longest programs at n=1..4, by enumeration in December 2026.
_LONGEST = (
    "10",
    "1001",
    "11010110",
    "1011101010100101",
    "10110110101101101011101110110110",
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity, a full tree or a shared program, and the longest program."""
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    return (parity, *_LONGEST[n - 1 : n])
