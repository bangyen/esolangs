"""Finite resource witnesses for the selector."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the parity table, which forces every input."""
    return ("".join(str(row.bit_count() & 1) for row in range(1 << n)),)
