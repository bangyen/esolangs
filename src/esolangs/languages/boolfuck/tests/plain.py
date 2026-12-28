"""The simplest Boolfuck generator: the table on the tape, a cell an entry.

Each input that is 1 moves the head its place value right, over zeros past the
entries; as far back as they reach is its row's.  An input's first bit is its
value, and the other seven go to a cell already spent.
"""

from esolangs.generation.projection import signed_sums


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    entries = "".join("+>" if entry == "1" else ">" for entry in table)
    reads = "".join(",[" + ">" * (1 << k) + "],,,,,,," for k in reversed(range(n)))
    back = "<" * (len(table) + 1)
    # An opening move only relabels cells.
    return (entries + ">" + reads + back + ";[+];;;+;;+;;").lstrip(">")


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: (tuple(1 << k for k in reversed(range(n))), table),
    ),
    "branching reads": ("_depth", 0),
    "state walk": ("walk", None),
    "signed weights": (
        "signed_sums",
        lambda lookup: [s for s in signed_sums(lookup) if min(s.weights) >= 0],
    ),
    "sums": ("signed_sums", ()),
    "swim": ("_SWIM", False),
    "swim reader": ("_READER", False),
    "swim clear": ("_CLEAR", False),
}
