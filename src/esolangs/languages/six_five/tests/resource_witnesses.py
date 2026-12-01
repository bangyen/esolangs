"""Sparse zero rows that overflow the marker budget in both read orders."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Make every zero row invariant under reversal of the inputs."""
    if n < 10:
        return ()
    count = 5 if n == 10 else 4 if n <= 13 else 3 if n <= 18 else 2 if n <= 35 else 1
    edge = (count - 1).bit_length()
    table = bytearray(b"1") * (1 << n)
    keys = (0, *range(1, 8, 2)) if n == 10 else range(count)
    for key in keys:
        if edge:
            prefix = f"{key:0{edge}b}"
            row = int(prefix + "1" * (n - 2 * edge) + prefix[::-1], 2)
        else:
            row = (1 << n) - 1
        table[row] = ord("0")
    return (table.decode(),)
