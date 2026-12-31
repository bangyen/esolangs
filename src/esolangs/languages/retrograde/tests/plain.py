r"""The simplest Retrograde generator: a tree of conditionals over the inputs.

The inputs sit in the first cells.  ``{{*B}{*A}}`` runs ``A`` on a one and ``B``
on a zero and leaves the cell as it was; a leaf of a 1 toggles the cell past the
inputs.  ``{`` before the setters and ``{*>\<}}`` there copy the answer one cell
on and run the tree back, every input cell ending 1.  The tree starts n+1 cells
west of the origin, so the walk east clears each 1 and ends on the copy there.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1

    def tree(depth: int, half: str) -> str:
        if depth == n:
            return "*" * int(half)
        middle = len(half) // 2
        arms = [tree(depth + 1, part) for part in (half[middle:], half[:middle])]
        one, zero = (f">{arm}<" if arm else "" for arm in arms)
        return f"{{{{*{zero}}}{{*{one}}}}}"

    body = ">".join("$" * n) + "<" * (n - 1) + tree(0, table) + ">" * n
    return "<" * (n + 1) + "{" + body + "{*>\\<}}" + "*>" * (n + 1)


ROUTES = {
    "constants": ("constant_span_test", lambda _table: lambda *_span: False),
    "ignored inputs": ("_test", lambda one, zero="": f"{{{{*{zero}}}{{*{one}}}}}"),
    "lookup": ("_lookup_parts", ...),
    "signed weights": ("signed_sums", ()),
}
