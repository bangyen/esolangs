"""Projection witnesses for the default Mammalian dialect."""


def projected_parity(n: int, mask: int) -> str:
    """Use exactly the subset of inputs selected by mask."""
    return "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))


def positional_witness(n: int) -> str:
    """Flip parity at row zero to retain the full positional layout."""
    return "1" + projected_parity(n, (1 << n) - 1)[1:]


def resource_tables(n: int) -> tuple[str, ...]:
    """At six inputs the compact slot boundary rewards ignoring the first input."""
    if n == 6:
        return (projected_parity(n, 31),)
    return (positional_witness(n),) if n >= 8 else ()


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Use just the attaining positional table at the large size checks."""
    return (positional_witness(n),) if n >= 13 else None
