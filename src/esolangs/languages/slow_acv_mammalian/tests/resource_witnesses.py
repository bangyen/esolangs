"""Projection witnesses for the default Mammalian dialect."""


def projected_parity(n: int, mask: int) -> str:
    """Use exactly the subset of inputs selected by mask."""
    return "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))


def positional_witness(n: int) -> str:
    """Flip parity at row one: asymmetric, so the full positional layout stays."""
    table = projected_parity(n, (1 << n) - 1)
    return table[0] + "0" + table[2:]


def resource_tables(n: int) -> tuple[str, ...]:
    """At n=4..6 three essential inputs and ignored leaders build the largest."""
    if 4 <= n <= 6:
        return (projected_parity(n, 7), positional_witness(n))
    return (positional_witness(n),) if n >= 2 else ()


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Use just the attaining positional table at the large size checks."""
    return (positional_witness(n),) if n >= 13 else None
