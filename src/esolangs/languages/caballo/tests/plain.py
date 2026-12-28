"""The simplest Caballo generator: a full tree over the inputs, a stack.

``dp`` keeps the stacks whose top is 1 and pops it, ``(p+dp-)`` those whose top
is 0; a leaf of a 1 pushes the 1 that prints.
"""


def plain(table: str) -> str:
    if len(table) == 1:
        return "i" * int(table)
    middle = len(table) // 2
    return f"(dp{plain(table[middle:])}+(p+dp-){plain(table[:middle])})"


ROUTES = {
    "constants": ("constant_span_test", lambda _table: lambda *_span: False),
    "ignored inputs": ("_test", "(dp{1}+(p+dp-){0})".format),
    "segment lookup": ("segment_lookup", None),
    "looped lookup": ("looped_lookup", None),
    "signed weights": ("signed_sum", None),
    "state walk": ("machine", None),
}
