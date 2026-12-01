"""Attaining witnesses for the finite size bounds."""

from itertools import product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining Boolean shapes and the existing resource witnesses."""
    if n <= 2:
        return (("01", "0100")[n - 1],)
    if n == 3:
        table = "".join(
            str(int(b and (a ^ c))) for a, b, c in product((False, True), repeat=3)
        )
        return (table,)
    if n == 4:
        table = "".join(
            str(int((not d if a else c ^ d) if b else c and d))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (table,)
    return ()
