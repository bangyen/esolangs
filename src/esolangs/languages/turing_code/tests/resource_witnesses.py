"""Witnesses for Turing Code's execution bound."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: every input is essential and, through n = 5, nothing packs."""
    return ("".join(str(row.bit_count() & 1) for row in range(1 << n)),)
