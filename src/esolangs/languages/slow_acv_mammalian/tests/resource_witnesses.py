"""Projection witnesses for the default Mammalian dialect."""


def projected_parity(n: int, mask: int) -> str:
    """Use exactly the subset of inputs selected by mask."""
    return "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))


def resource_tables(n: int) -> tuple[str, ...]:
    """At six inputs the compact slot boundary rewards ignoring the first input."""
    return (projected_parity(n, 31),) if n == 6 else ()


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Use just the attaining parity table at the large size checks."""
    return (projected_parity(n, (1 << n) - 1),) if n >= 13 else None
