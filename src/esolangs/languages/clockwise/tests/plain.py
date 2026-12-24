"""The simplest Clockwise generator: a full decision tree with a return rail.

An eastbound node reads a character, whose last bit stays, and a 0 turns south
to its own subtree, two rows a leaf.  Three turns head it east again.  A leaf
prints its digit's seven bits and turns onto the rail with a nonzero
accumulator; the rail zeroes it, so the turns further down let it by.
"""

NODE = "S.......!"


def plain(table: str) -> str:
    size = len(table)
    # The leaf's digit, and the rail beside it.
    lines = [" S;+;;+;;;" + "; +;"[2 * int(entry) :][:2] + "?" for entry in table]
    width = len(NODE) * (size.bit_length() - 1) + len(lines[0])
    grid = [[" "] * width for _ in range(2 * size + 1)]
    for leaf, line in enumerate(lines):
        # The 1 side is drawn first, on the node's own row.
        row = 2 * (size - 1 - leaf)
        grid[row][width - len(line) :] = line
        grid[row + 1][-1] = "S"
    column, rows = 0, 2 * size
    while rows > 2:
        for row in range(0, 2 * size, rows):
            grid[row][column + 1 : column + 1 + len(NODE)] = NODE
            turn, zero = column + len(NODE), row + rows // 2
            grid[zero][turn - 1] = "R"
            grid[zero + 1][turn - 1] = grid[zero + 1][turn] = "R"
        column += len(NODE)
        rows //= 2
    grid[-1][0] = grid[-1][-1] = "R"
    return "\n".join("".join(line).rstrip() for line in grid)


ROUTES = {
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_lookups", []),
    "split": ("split_chains", ()),
    "diagram": ("_diagram", None),
    "merged rails": ("_merged", None),
    "four lanes": ("_four_lane", None),
}
