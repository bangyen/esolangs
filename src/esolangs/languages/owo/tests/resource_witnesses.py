"""Resource maxima witnesses for OwO."""

from __future__ import annotations

_SMALL = {1: ("10",), 2: ("1000",), 3: ("11100000",)}


def resource_tables(n: int) -> tuple[str, ...]:
    """Chunks 0 and 1 of the index order all ones, the last ones all zeros.

    Laps telescope, so only those chunks and the one a row stops at count.
    """
    # A constant holds the most bits through n = 6.
    constant = ("0" * (1 << n),) if n <= 6 else ()
    if n in _SMALL:
        return _SMALL[n] + constant
    count = 1 << (n - 2)
    order = ["1111", "1111"]
    order += [f"{1 + at % 14:04b}" for at in range(count - 5)]
    order += ["0000"] * (count - len(order))
    if n == 4:
        order = ["1111", "1110", "0000", "0000"]
    # From n = 10 the index comes from raised cells, below from the first digit.
    if n >= 10:
        return ("".join(reversed(order)),)
    half = count >> 1
    return (
        "".join(order[count - 2 - 2 * (at % half) + at // half] for at in range(count)),
        *constant,
    )
