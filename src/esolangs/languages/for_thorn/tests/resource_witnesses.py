"""Attaining witnesses for the finite size bounds."""

from itertools import product
from random import Random

from esolangs.generation.projection import reflected_table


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
    if n < 7:
        return (format(Random(1847).getrandbits(1 << n), f"0{1 << n}b"),)
    width = 8
    blocks = (1 << n) // width
    count = 1 << (blocks.bit_length() // 2)
    while count > 1 << (width - 2):
        width *= 2
        blocks //= 2
        count = 1 << (blocks.bit_length() // 2)

    def mask(index: int) -> str:
        return f"0{index % count:0{width - 2}b}1"

    ordered = "".join(
        mask(i) + mask(i + count // 4 + i // count) for i in range(blocks // 2)
    )
    return (reflected_table(ordered, n),)
