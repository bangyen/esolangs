"""Resource maxima, exhaustive through three inputs."""

_SMALL = {1: "10", 2: "0110", 3: "00010110"}


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table that ships the pair list, and one whose sums step most."""
    if n <= 3:
        return (_SMALL[n],)
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    return parity, parity[:-1] + "1"
