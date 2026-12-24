r"""The simplest Back generator: a decision tree with a halt a leaf.

The left column writes each input to its own cell, from the last, which goes to
the answer cell ``n``: ``-`` and then the input's ``-`` or ``+`` leave a 0 or a 1.
A test runs on for a cleared cell and drops to its own row for a set one, and a
leaf leaves, flips, clears or sets the last input for its two rows.  It is drawn
mirrored, which leaves no blanks at a line's start.
"""

from itertools import count


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    load = ">" * n + "-$<" + "<-$" * (n - 1)
    height = max(len(table) // 2, len(load) + 1)
    grid = {(height - 1 - at, 0): char for at, char in enumerate(load)}
    rows = count(1)

    def draw(row: int, column: int, entries: str) -> None:
        if len(entries) == 2:
            leaf = {"01": "*", "10": "-*", "00": "+-*", "11": "+--*"}[entries]
            code = ">" * ((3 * n - column + 1) // 3) + leaf
            grid.update({(row, column + at): char for at, char in enumerate(code)})
            return
        half = len(entries) // 2
        grid.update({(row, column + at): char for at, char in enumerate("+/>")})
        draw(row, column + 3, entries[:half])
        down = next(rows)
        grid.update({(down, column + 1): "/", (down, column + 2): ">"})
        draw(down, column + 3, entries[half:])

    draw(0, 1, table)
    wide = max(column for _, column in grid) + 1
    grid = {(row, wide - column): char for (row, column), char in grid.items()}
    # The beam starts east at the top left, and wraps round into the load.
    grid |= {(0, 0): "\\", (0, wide): "\\", (0, wide + 1): "\\"}
    grid |= {(1, 0): "/", (1, wide + 1): "\\"}
    lines = [[" "] * (wide + 2) for _ in range(height)]
    for (row, column), char in grid.items():
        lines[row][column] = char
    return "\n".join("".join(line).rstrip() for line in lines)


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
    "halves in step": ("walk._in_step", lambda inputs: inputs[::-1]),
    "paired ends": ("walk._paired_ends", lambda inputs: inputs[::-1]),
}
