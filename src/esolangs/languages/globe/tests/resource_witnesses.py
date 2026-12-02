"""Tables attaining the execution and source-size bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    rows = 1 << n
    parity = "".join(str(row.bit_count() & 1) for row in range(rows))
    if n < 6:
        return (parity,)
    # An odd stride cycles through the octets. Offset each subsequent
    # cycle so its leading input remains essential after projection.
    octets = "".join(f"{(73 * i + (i >> 8)) % 256:08b}" for i in range(rows // 8))
    return parity, octets
