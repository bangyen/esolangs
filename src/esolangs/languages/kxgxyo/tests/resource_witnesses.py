"""Witnesses for kxgxyo's exact resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: a full tree with half its last-level pairs 10; at n=1, 10."""
    if n == 1:
        return ("10",)
    return ("".join(str(row.bit_count() & 1) for row in range(1 << n)),)
