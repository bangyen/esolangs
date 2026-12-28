"""The simplest IRC trench generator: the table, then a read an input."""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    # A 1 lets layer 1 step the input's weight along the table.
    reads, half = [], len(table) // 2
    while half:
        reads.append("?#," + "^" * half)
        half //= 2
    return table + ".0".join(reads) + ",0!~"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(
            tuple(1 << k for k in reversed(range(n))), table
        ),
    ),
    "signed weights": ("signed_sums", ()),
    "state walk": ("_walk", None),
    "pair cells": ("_PAIRS", False),
}
