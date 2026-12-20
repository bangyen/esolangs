"""Witnesses for the finite source maxima."""

import random


def _shuffled(n: int, suffix: int) -> str:
    """Every subtable of ``suffix`` inputs equally often, in a fixed shuffle.

    The shuffle repeats no larger block often enough for the tree to win.
    """
    rows = 1 << suffix
    blocks = [f"{value:0{rows}b}" for value in range(1 << rows)]
    blocks *= max(1, (1 << (n - suffix)) // len(blocks))
    random.Random(n).shuffle(blocks)
    return "".join(blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    """Attain the proved source maxima."""
    size = (
        "10",
        "1110",
        "11101001",
        "1110110110000100",
        "00010010011110111011011100100001",
    )
    if n > len(size):
        return (_shuffled(n, 1 if n <= 8 else 2 if n <= 14 else 3),)
    return (size[n - 1],)
