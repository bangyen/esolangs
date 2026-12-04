"""Witnesses for !dragon!eater!67!loves!eating!children!'s resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity tests every level; the size witness maximizes every node.

    The worst last-level node is ``10`` (6 chars) beside ``00`` (2); above
    that, the two orders of the worst pair stay distinct at every level.
    """
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 1:
        return (parity, "10")
    a, b = "0010", "1000"
    for _ in range(n - 2):
        a, b = a + b, b + a
    # Parity counts from n=5; row 2 flipped keeps it a tree.
    flipped = parity[:2] + str(1 - int(parity[2])) + parity[3:]
    return (parity, a, b, flipped)
