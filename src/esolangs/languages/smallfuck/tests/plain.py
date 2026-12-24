"""The simplest Smallfuck generator: walk right by the row, then left past the table.

A set input moves the pointer its weight right, onto a zero cell, so the pointer
stops at cell 3 plus the row.  Each entry steps left once, and only the row's own
lands on cell 2, the answer.  Going on past the left end halts.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    walk = "".join(f"$[{'>' * (1 << n - 1 - i)}]" for i in range(n))
    return ">>>" + walk + "".join("<" + "*" * int(answer) for answer in table)


ROUTES = {
    "banded tree": ("_narrow", None),
    "word lookup": ("shorter_word", None),
    "xor chain": ("_xor_chain", None),
    "signed weights": ("signed_sums", ()),
    "split": ("split_lookups", ()),
    "state walk": ("walk", None),
}
