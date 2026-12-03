"""Attaining tables for small size maxima."""

from itertools import product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    if n <= 2:
        return (("10", "0110")[n - 1],)
    if n == 3:
        table = "".join(
            str(int(a ^ b ^ d)) for a, b, d in product((False, True), repeat=3)
        )
        return (table,)
    if n == 4:
        table = "".join(
            str(int((c == d if b else not (c or d)) if a else b ^ c ^ d))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (table,)
    if n == 5:
        return ("01101001" + "10011000" * 2 + "10001001",)
    if n == 6:
        return (f"{0x6998898686699889:064b}",)
    return ()
