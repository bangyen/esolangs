"""The simplest EGL generator: the table in one row, walked by each input's place.

Row 0 takes the reads, row 1 their counters and row 2 a cell a table row; a
read that is 1 moves its place value right.
"""

from esolangs.generation.projection import WeightedLookup


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    cells = ">".join("+" * int(entry) for entry in table)
    reads = "".join(
        "xv++++++(-^--------v)^(-" + ">" * (1 << k) + ")" for k in reversed(range(n))
    )
    return f"{len(table)},3:vv{cells}%^<{reads}vv="


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << k for k in range(n))[::-1], table),
    ),
    "four rows a column": ("_stacked", None),
    "two rows a cell": ("_paired", None),
    "folded rows": ("_columns", lambda size: size),
    "signed sums": ("_summed", None),
    "state walk": ("_walked", None),
}
