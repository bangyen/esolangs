"""Named witnesses for the generated resource bounds."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """A random table, a mostly-ones table and parity."""
    size = 1 << n
    # Every table at n = 3: 01000110 alone reaches the workspace's 95 bits.
    extra = ("01000110",) if n == 3 else ()
    return (
        *extra,
        f"{Random(1).getrandbits(size):0{size}b}",
        "1" * (size - 1) + "0",
        "".join("01"[i.bit_count() % 2] for i in range(size)),
    )
