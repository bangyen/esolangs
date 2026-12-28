"""The simplest Retrograde generator: a tree of conditionals over the inputs.

The inputs sit in the first cells.  ``{{*B}{*A}}`` runs ``A`` on a one and ``B``
on a zero and leaves the cell as it was; a leaf of a 1 toggles the cell past the
inputs, where the pointer ends.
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

    return ">".join("$" * n) + "<" * (n - 1) + tree(0, table) + ">" * n


ROUTES = {
    "constants": ("constant_span_test", lambda _table: lambda *_span: False),
    "ignored inputs": ("_test", lambda one, zero: f"{{{{*{zero}}}{{*{one}}}}}"),
    "lookup": ("lookup_layout", ...),
    "signed weights": ("signed_sums", ()),
}
