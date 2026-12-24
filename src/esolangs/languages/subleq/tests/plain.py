"""The simplest Subleq generator found: print the cell at the row's address."""


def plain(table: str) -> str:
    """Double a sum and take each byte off it; it ends at minus (row + 48 (T - 1)).

    Taking it off the print's own operand points that at the row's cell.
    """
    n = len(table).bit_length() - 1
    code: list[int] = []

    def subtract(a: int, b: int) -> None:
        code.extend((a, b, len(code) + 3))

    show = 15 * n + 3
    total, copy, cells = show + 6, show + 7, show + 8
    for _ in range(n):
        subtract(total, copy)
        subtract(copy, total)
        subtract(-1, copy)
        subtract(copy, total)
        subtract(copy, copy)
    subtract(total, show)
    subtract(cells - 48 * (len(table) - 1), -1)
    code += [0, 0, -1, 0, 0, *(48 + int(answer) for answer in table)]
    return " ".join(map(str, code))


ROUTES = {
    "tree": ("in_input_order", None),
    "lookup": ("_packed_nonconstant", None),
    "split": ("split_tables", ()),
    "state walk": ("walks", ()),
    "summed reads": ("subleq_summed", None),
    "class counts": ("subleq_classed", None),
}
