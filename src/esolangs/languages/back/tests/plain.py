r"""The simplest Back generator: a decision tree with a halt a leaf.

The left column writes each input's complement to its own cell (a 0 is ``-``, a 1
is ``+``, which skips the blank after it) and walks back to the first.  The tree
grows up from the last line: ``+/`` goes on for a cleared cell and turns north
for a set one.  Cell ``n`` is the answer.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    load = "\\" + "$ >" * n + "<" * n + "\\"
    height = max(len(table), len(load))
    grid = [[" "] * (3 * n + 3) for _ in range(height)]
    for line, char in zip(grid[-len(load) :], load, strict=True):
        line[0] = char
    if height > len(load):
        grid[0][0], grid[height - len(load)][0] = "\\", " "

    def draw(bottom: int, column: int, entries: str) -> None:
        if len(entries) == 1:
            grid[bottom][column : column + 2] = "-*" if entries == "1" else "* "
            return
        half = len(entries) // 2
        grid[bottom][column : column + 3] = "+/>"
        grid[bottom - half][column + 1 : column + 3] = "/>"
        draw(bottom, column + 3, entries[half:])
        draw(bottom - half, column + 3, entries[:half])

    draw(height - 1, 1, table)
    return "\n".join("".join(line).rstrip() for line in grid)


ROUTES = {
    "fold": ("_back_htree", None),
    "chunks": ("_packed_back", None),
    "reversed inputs": ("symmetric_outputs", None),
    "signed weights": ("_summed", ()),
    "split": ("_split", ()),
    "state walk": ("grid_walks", ()),
}
