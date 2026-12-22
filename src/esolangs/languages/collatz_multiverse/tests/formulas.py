"""Collatz Multiverse source-size terms and attaining tables."""

import random


def size_witness(n: int) -> str:
    """Every byte as often, shuffled: few repeats longer than a byte."""
    assert n >= 11
    cells = [f"{byte % 256:08b}" for byte in range(1 << (n - 3))]
    random.Random(4).shuffle(cells)
    return "".join(cells)
