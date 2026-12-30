"""The simplest Smallfuck generator: walk right by the row, then left past the table.

A set input clears its flag and moves the pointer its weight right, onto a zero
cell, so the pointer stops at cell 1 plus the row on a blank tape.  Cell 0 is set
first; each entry steps left once and a 0 clears the cell it reaches, which only
the row's own, on cell 0, holds set.  Going on past the left end halts there.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    steps = "".join(f"$[*{'>' * (1 << n - 1 - i)}]" for i in range(n))
    marks = "".join("<" + "[*]" * (answer == "0") for answer in table)
    return "*>" + steps + marks


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "signed weights": ("signed_sums", ()),
    "branches": ("_branching", None),
    "state walk": ("walk", None),
    "painted walks": ("_WALKS", ("mark",)),
}
