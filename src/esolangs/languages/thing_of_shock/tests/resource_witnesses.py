"""Witnesses for Thing of Shock's exact execution bound."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: every input is essential, so the read is at 2+3n."""
    return ("".join(str(row.bit_count() & 1) for row in range(1 << n)),)
