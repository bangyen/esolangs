"""Resource maxima from exhaustive small tables."""

from itertools import product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return an attaining execution or size witness."""
    if n == 4:
        return (
            "".join(
                str(int(c ^ b if a else c and (d ^ b)))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return (("10", "1110", "11101011")[n - 1],) if n <= 3 else ()
