r"""The simplest 2D-Reverse generator: a full binary tree with a halt a leaf.

The top row embeds the inputs, and the tree below runs west, so each ``1`` steps
memory pointer 1 back an input: the last input is tested first.  ``X`` sends a 0
south and a 1 north.  No two paths meet, as the language could not merge them.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    width = 2 * n + 6
    grid = [[" "] * width for _ in range(2 * len(table))]
    grid[0][: 2 * n] = "$" + "1".join("?" * n)
    grid[0][-1] = "\\"

    def draw(top: int, column: int, depth: int, row: int) -> int:
        """Draw the subtree with its first line at ``top``; return its root's line."""
        if depth == n:
            # Heading west ``+`` writes -1, which two quarter turns negate.
            leaf = "1+CC@" if table[row] == "1" else "1@"
            grid[top][column - len(leaf) + 1 : column + 1] = leaf[::-1]
            return top
        rows = 1 << (n - depth)
        root = top + rows - 1
        one = draw(top, column - 2, depth + 1, row | 1 << depth)
        zero = draw(top + rows, column - 2, depth + 1, row)
        grid[root][column] = "X"
        grid[one][column], grid[zero][column] = "\\", "/"
        if depth:
            grid[root][column + 1] = "1"
        return root

    root = draw(1, width - 2, 0, 0)
    grid[root][-1] = "/"
    return "\n".join("".join(line).rstrip() for line in grid)


ROUTES = {
    "diagram": ("_diagram", None),
    "class counts": ("counted_lookup", None),
    "signed weights": ("signed_sum", None),
    "split": ("chained_lookups", ()),
    "state walk": ("walk", None),
}
