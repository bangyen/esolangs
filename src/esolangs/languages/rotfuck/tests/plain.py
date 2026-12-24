"""The simplest ROTfuck generator: the pointer walks a strip of the table.

Entries stand on every other cell.  Each input is read on the cell between them
that the ones before it lead to, and a 1 moves on by twice its place value.
"""

CYCLE = "+-><,.[]"


def plain(table: str) -> str:
    code = "".join(">" + "+" * int(entry) + ">" for entry in table)
    code += "<" * (2 * len(table))
    place = len(table) // 2
    while place:
        code += "," + "-" * 48 + "[-"
        # A trip has to turn the cycle fully, and nothing inside may look like a
        # bracket from the "[", which rules moves out at the fifth command.
        moves, at = place, 2
        while moves or at % 8:
            if at % 8 != 4 and moves:
                code += ">>"
                moves -= 1
            else:
                code += "><" if at % 8 == 6 else "-+"
            at += 2
        code += "]"
        place //= 2
    code += ">" + "+" * 48 + "."
    # A command is written as many steps on as were run before it.
    return "".join(CYCLE[(CYCLE.index(c) + k) % 8] for k, c in enumerate(code))


ROUTES = {
    "symmetric counts": ("symmetric_outputs", None),
    "signed weights": ("signed_sums", ()),
    "paired rows": ("_paired", "+" * 30000),
    "folded halves": ("_folded", None),
    "split": ("_split", ()),
    "state walk": ("walks", ()),
    "held walk": ("held_walks", ()),
}
