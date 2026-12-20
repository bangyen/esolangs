"""Witnesses for !dragon!eater!67!loves!eating!children!'s resource bounds."""

import random


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity tests every level; the size witness maximizes every node.

    The worst last-level node is ``10`` (6 chars) beside ``00`` (2); above
    that, the two orders of the worst pair stay distinct at every level.
    From n=4 the chunk lookup ships, dearest where items change every chunk.
    """
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 1:
        return (parity, "10")
    a, b = "0010", "1000"
    for _ in range(n - 2):
        a, b = a + b, b + a
    shuffled = f"{random.Random(1847).getrandbits(1 << n):0{1 << n}b}"
    # The longest program over every four-input table.
    longest = ("1110101100010100",) if n == 4 else ()
    return (parity, a, b, *((shuffled,) if n >= 4 else ()), *longest)
