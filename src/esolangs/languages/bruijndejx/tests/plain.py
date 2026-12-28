"""The simplest Bruijndejx generator: a tree of reads, each leaf an answer."""


def plain(table: str) -> str:
    def tree(rows: str) -> str:
        if len(rows) == 1:
            return "*\\." if rows == "1" else "*/."
        half = len(rows) // 2
        return tree(rows[half:]) + tree(rows[:half]) + "Q:"

    # Q takes the term for a 1 and the term for a 0; an expression's last dots
    # may be left out.
    return "Q=[[1 0 1?]];" + tree(table).rstrip(".:")


ROUTES = {
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "list of leaves": ("_RUNS", ()),
    "signed weights": ("signed_sums", ()),
    "state walk": ("machine", None),
    "blocks": ("_blocks", None),
    "halves": ("_halves", None),
}
