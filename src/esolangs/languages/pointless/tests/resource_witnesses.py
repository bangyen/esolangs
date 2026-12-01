"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witnesses import _pointless_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_pointless_worst(n),) if n >= 2 else ()


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining Boolean shapes and the existing resource witnesses."""
    other = _other_witnesses(n)
    if n <= 2:
        return (*other, ("01", "0110")[n - 1])
    if n == 3:
        table = "".join(
            str(int((b or not c) if a else b and c))
            for a, b, c in product((False, True), repeat=3)
        )
        return (*other, table)
    if n == 4:
        table = "".join(
            str(int(c ^ (b and d) if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (*other, table)
    return other
