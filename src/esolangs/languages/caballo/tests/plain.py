"""The simplest Caballo generator: a full tree over the inputs, a stack.

``dp`` keeps the stacks whose top is 1 and pops it, ``(p+dp-)`` those whose top
is 0; a leaf of a 1 pushes a 1, and a last ``i`` prints ``[1]`` or ``[2]``.
"""


def plain(table: str) -> str:
    return _tree(table) + "i"


def _tree(table: str) -> str:
    if len(table) == 1:
        return "i" * int(table)
    middle = len(table) // 2
    return f"(dp{_tree(table[middle:])}+(p+dp-){_tree(table[:middle])})"


ROUTES = {
    "constants": ("constant_span_test", lambda _table: lambda *_span: False),
    "ignored inputs": ("_test", "(dp{1}+(p+dp-){0})".format),
    "shifted tree": ("shifted_tree", ...),
    "segment lookup": ("segment_lookup", None),
    "looped lookup": ("looped_lookup", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("machine", None),
}
