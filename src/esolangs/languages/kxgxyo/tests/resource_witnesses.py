"""Witnesses for kxgxyo's exact resource bounds."""

# The longest programs at n=1..4, by enumeration in December 2026.
_LONGEST = (
    "10",
    "1001",
    "11010110",
    "1011101010100101",
    "10110110101101101011101110110110",
    f"{0xBB6E9EE1D89E9B6E:064b}",
    f"{0xD2D9E121636234B272D23278D1362387:0128b}",
    f"{0x7EC8B7B887C8CEC88787C8ECEF8C8C8BE7878E78E78CE7E7C8CBEC788CEC87B8:0256b}",
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity, a full tree or a shared program, and the longest program."""
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    return (parity, *_LONGEST[n - 1 : n])
