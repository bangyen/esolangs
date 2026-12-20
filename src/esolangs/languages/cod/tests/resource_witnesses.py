"""Named witnesses for the generated resource bounds."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """A random table, a mostly-ones table and parity, which shares most."""
    size = 1 << n
    return (
        f"{Random(1).getrandbits(size):0{size}b}",
        "1" * (size - 1) + "0",
        "".join("10"[i.bit_count() % 2] for i in range(size)),
    )
