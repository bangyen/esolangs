"""The simplest Befunge generator: print the table's cell at the row number."""


def plain(table: str) -> str:
    """Draw the table below the code, cut into rows of 80 past the first 80 cells.

    The 80x25 torus holds ten inputs this way.
    """
    n = len(table).bit_length() - 1
    code = "&" + "2*&+" * (n - 1)
    if len(table) <= 80:
        return f"{code}1g,@\n{table}"
    eighty = "891+*0+"
    code += f":{eighty}%\\{eighty}/1+g,@"
    return "\n".join([code, *(table[i : i + 80] for i in range(0, len(table), 80))])


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "weighted sums": ("_summed", None),
    "state walk": ("_walked", None),
    "packed cells": ("_packed_befunge", ...),
    "four answers a cell": ("_nibbles", []),
    "eight answers a byte": ("_byte8", []),
    "data on the code row": ("_inlined", None),
}
