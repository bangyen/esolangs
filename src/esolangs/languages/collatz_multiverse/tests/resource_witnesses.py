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
    if n == 7:
        return (
            *other,
            "0001100000000101011111110101001100101000111111110000011010110000"
            "0011110011100011101001010001110101111111011101001000100101110000",
        )
    if n == 8:
        return (
            *other,
            "0101101001111100110101101000101111100001000001011111100010100010"
            "1011000000011011010101010111000010111101010011011100010100000111"
            "0000100101001100100110010100011001100111011110001101100001011110"
            "1100011000010010000111101001110111010111010011001000111000111000",
        )
    if n in (9, 10):
        counts: tuple[int, ...] = (6, 9, 9, 6, 7, 9, 10, 6, 10, 6, 8, 8, 8, 8, 10, 8)
        if n == 10:
            counts = tuple(count + 8 for count in counts)
        return (
            *other,
            "".join(f"{mask:04b}"[::-1] * count for mask, count in enumerate(counts)),
        )
    return other
