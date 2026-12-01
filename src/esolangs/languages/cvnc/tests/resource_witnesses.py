"""Named witnesses for small CV(N)(C) resource maxima."""

from itertools import product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return execution and size maximizers from exhaustive measurements."""
    if n == 4:
        return (
            "".join(
                str(int(d ^ (not a) ^ (not b and c)))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return {
        1: ("10",),
        2: ("1110", "1001"),
        3: ("11111110", "10101001"),
    }.get(n, ())
