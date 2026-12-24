"""The simplest Smallfuck generator: walk right by the row, then left past the table.

A set input moves the pointer its weight right, onto a zero cell, so the pointer
stops at cell 3 plus the row.  Each entry steps left once, and only the row's own
lands on cell 2, the answer.  Going on past the left end halts.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    steps = "".join(f"$[{'>' * (1 << n - 1 - i)}]" for i in range(n))
    marks = "".join("<" + "*" * int(answer) for answer in table)
    return ">>>" + steps + marks.rstrip("<")


ROUTES = {
    "ignored inputs": ("essential_inputs", lambda _table, n: list(range(n))),
    "signed weights": ("signed_sums", ()),
    "word lookup": ("word_lookup", None),
    "state walk": ("walk", None),
}
