"""The least Fish program, and the optimizations over it."""

from esolangs.generation.projection import SignedSum, WeightedLookup, signed_sums


def plain(table: str) -> str:
    """Index the table by the bytes' weighted sum, less what their 48s add."""
    n = len(table).bit_length() - 1
    reads = "i"
    for left in range(n - 1, 0, -3):
        # Three inputs at a time: 8 times the sum, then their 4, 2 and 1.
        three = range(min(3, left) - 1, -1, -1)
        reads += f"{2 ** len(three)}*"
        reads += "".join(f"i{1 << k}*+" if k else "i+" for k in three)
    column = len(reads)
    while True:
        # The sum is 48 * (2^n - 1) over the row, and the table starts here.
        shift = 48 * (2**n - 1) - column
        code = f"{reads}{_least(abs(shift))}{'-' if shift >= 0 else '+'}0go;"
        if len(code) <= column:
            return code.ljust(column) + table
        column += 1


def _least(value: int) -> str:
    """Spell a number: a digit, a product and a digit, a character, or doubled."""
    if value < 16:
        return f"{value:x}"
    small = [
        f"{a:x}{value // a:x}*" + (f"{value % a:x}+" if value % a else "")
        for a in range(2, 16)
        if 2 <= value // a <= 15
    ]
    best = min(small, key=len, default="")
    if len(best) == 3 or not chr(value).isprintable():
        return best or _doubled(value)
    return f"'{chr(value)}'"


def _doubled(value: int) -> str:
    if value < 16:
        return f"{value:x}"
    return _doubled(value // 2) + "2*" + "1+" * (value % 2)


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << (n - 1 - i) for i in range(n)), table)


def _positive(projected: WeightedLookup) -> list[SignedSum]:
    return [found for found in signed_sums(projected) if not found.low]


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("input_weights", _every_input),
    "packed cells": ("_packed", ""),
    "squared divisor": ("_squared", ""),
    "signed weights": ("signed_sums", _positive),
    # Last: both stand in for one function.
    "counted inputs": ("signed_sums", ()),
    "state walk": ("_walked", ""),
}
