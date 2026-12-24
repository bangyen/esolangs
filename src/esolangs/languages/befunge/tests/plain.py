"""The simplest Befunge generator found: index the table drawn below the code."""


def plain(table: str) -> str:
    """Fold the bits into a row number and print the cell at (row % 64, row / 64).

    The 80x25 torus holds ten inputs this way.
    """
    n = len(table).bit_length() - 1
    code = "0" + "2*&+" * n + ":88*%\\88*/1+g,@"
    return "\n".join([code, *(table[i : i + 64] for i in range(0, len(table), 64))])


ROUTES = {
    "constant half": ("_constant_halves", ()),
    "constant quarter": ("_constant_quarters", ()),
    "symmetric and weighted": ("_symmetric", ()),
    "state walk": ("_walked", ()),
    "state walk in step": ("_stepped", ()),
    "split": ("_split", ()),
    "nibble cells": ("_one_row_nibbles", None),
    "six-bit cells": ("_packed_befunge", None),
}
