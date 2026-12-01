"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witnesses import _intercal_chars_worst, _intercal_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        (_intercal_worst(n), *((_intercal_chars_worst(n),) if n <= 23 else ()))
        if 3 <= n <= 25
        else ()
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    other = _other_witnesses(n)
    if n <= 2:
        return (
            *other,
            ("10", "0110")[n - 1],
        )
    if n == 3:
        table = "".join(
            str(int(int(a) + int(b) + int(d) == 1))
            for a, b, d in product((False, True), repeat=3)
        )
        return (
            *other,
            table,
        )
    if n == 4:
        table = "".join(
            str(int(a ^ b ^ c ^ d)) for a, b, c, d in product((False, True), repeat=4)
        )
        return (
            *other,
            table,
        )
    return other
