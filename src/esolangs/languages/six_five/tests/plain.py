"""The simplest 6-5 generator: the pointer walks a strip of the table.

Answers stand in every other cell left of the origin, the last nearest it.  Each
input is read on the cell between them that the ones before it lead to, and
steps on once a unit of its weight if it is a 1.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    size = len(table)
    code = "3" + "33".join({"0": "", "1": "62"}[x] for x in table[::-1]) + "3"
    while size > 1:
        size //= 2
        # 48 or 49 less 17 is 31 or 32, and V is 31.
        code += "B992" + "7V1" * size
    return code + "13" + "6" * 8 + "A"


def _every_input(table: str, n: int) -> WeightedLookup:
    return WeightedLookup(tuple(1 << n - 1 - i for i in range(n)), table)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("input_weights", _every_input),
    "signed weights": ("signed_sums", ()),
    "four rows a cell": ("_six_five_packed", ""),
    "mark loops": ("_MARK_LOOPS", False),
    "adjacent cells": ("_ADJACENT", False),
    "free codebook": ("_FREE_CODEBOOK", False),
    "torus codebook": ("_TORUS_CODEBOOK", False),
    "free variants": ("_FREE_VARIANTS", False),
    "state walk": ("walked", ""),
}
