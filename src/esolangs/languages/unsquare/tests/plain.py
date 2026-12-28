"""The simplest Unsquare generator: the table on the stack, popped down to its row.

Entries are pushed last row first; a read that is 1 pops its place value in
entries, by a loop that its last pop, a table bit, ends.
"""

from esolangs.generation.projection import signed_sums


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    pushes = "".join("OI"[int(entry)] for entry in reversed(table))
    reads = "".join("iA>-<x>" + "A" * (1 << k) + "<" for k in reversed(range(n)))
    return pushes + reads + "A" + "+" * 24 + "Po"


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: (tuple(1 << k for k in reversed(range(n))), table),
    ),
    "two rows a cell": ("_paired", None),
    "counted pops": ("_counted", None),
    "looped Horner": ("_LOOPED", False),
    "state walk": ("_walked", None),
    "signed weights": (
        "signed_sums",
        lambda lookup: [s for s in signed_sums(lookup) if min(s.weights) >= 0],
    ),
    "sums": ("signed_sums", ()),
}
