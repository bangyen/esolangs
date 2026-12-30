r"""The simplest Back generator: a decision tree with a halt a leaf.

The first row writes each input to its own cell, the last one's being the answer
cell ``n``: ``-`` and then the input's ``-`` or ``+`` leave a 0 or a 1.  It turns
down into the tree, which grows west, so no line starts with blanks for it.  A
test runs on for a cleared cell and drops to its own row for a set one, which it
clears, and a leaf leaves, flips, clears or sets the last input: every other cell
ends 0.
"""

from itertools import count


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    load = "-$>" * (n - 1) + ">-$" + "<" * n
    grid = {}
    rows = count(1)

    def draw(row: int, column: int, entries: str) -> None:
        if len(entries) == 2:
            leaf = {"01": "*", "10": "-*", "00": "+-*", "11": "+--*"}[entries]
            code = ">" * (n - (column - 1) // 4) + leaf
            grid.update({(row, column + at): char for at, char in enumerate(code)})
            return
        half = len(entries) // 2
        test = ((0, "+"), (1, "/"), (3, ">"))
        grid.update({(row, column + at): char for at, char in test})
        draw(row, column + 4, entries[:half])
        down = next(rows)
        grid.update({(down, column + 1 + at): char for at, char in enumerate("/->")})
        draw(down, column + 4, entries[half:])

    draw(0, 1, table)
    wide = max(len(load), *(column for _, column in grid))
    lines = [[" "] * (wide + 1) for _ in range(len(table) // 2)]
    lines[0][wide] = "/"
    for (row, column), char in grid.items():
        lines[row][wide - column] = char
    tree = ("".join(line).rstrip() for line in lines)
    return "\n".join((load.ljust(wide) + "\\", *tree))


def _unshared(table: str) -> tuple[tuple[int, ...], ...]:
    """Number every subtree apart, and none as a constant."""
    ids = count(2)
    levels = range(len(table).bit_length())
    return tuple(tuple(next(ids) for _ in range(1 << level)) for level in levels)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: ((1,) * n, table),
    ),
    "shared subtrees": ("subtree_ids", _unshared),
    "chunks": ("_packed_back", None),
    "state walk": ("grid_walks", ()),
}
