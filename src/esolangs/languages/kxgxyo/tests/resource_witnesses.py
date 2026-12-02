"""Witnesses for kxgxyo's exact resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: a full tree, so every input is read and every node is drawn."""
    return ("".join(str(row.bit_count() & 1) for row in range(1 << n)),)
