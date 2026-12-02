"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witness_builders import _collatz_chars_worst
from tests.proofs._witnesses import _collatz_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_collatz_worst(n), _collatz_chars_worst(n)) if n >= 3 else ()


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    other = _other_witnesses(n)
    if n == 3:
        table = "".join(
            str(int(d and (a or b))) for a, b, d in product((False, True), repeat=3)
        )
        return (
            *other,
            table,
        )
    if n == 4:
        table = "".join(
            str(int((not (c and d) if b else c or not d) if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (
            *other,
            table,
        )
    if n == 5:
        return (*other, "11000100011011100011000110011011")
    if n == 6:
        # All sixteen masks, with the two pad positions chosen for both polarities.
        return (
            *other,
            "1111100001001100001010100110111000011001010111010011101101110000",
        )
    return other
