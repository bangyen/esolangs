r"""The simplest LaserFuck generator: a decision tree over inputs brought to 0 or 1.

The first two columns turn any starting heading east.  Cell 1 counts 48 down off
every input and ends at 0, the answer unless a leaf adds one; every other cell
ends at -1, which is not printed.  Sections run east and return west.
"""

#: Repeat what is between while the cell is set: back along the line below.
_BACK = "#/)"


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    loop = ">-" * n + "<" * n + "-"
    grid = [
        " }}" + "+" * 8 + "}>++++++<-" + _BACK + "->v",
        "|o^" + " " * 8 + "^" + " " * 10 + "{",
        " _",
        "v" + " " * 25 + "{",
        "}" + ">," * n + "<" * n + "v",
        "v" + " " * (3 * n) + "{",
        "}}" + loop + _BACK + ">" * n + "v",
        " ^" + " " * (len(loop) + 1) + "{",
        "v" + " " * (len(loop) + n + 4) + "{",
    ]
    tree = [[" "] * (5 * n + 4) for _ in table]

    def draw(top: int, column: int, entries: str) -> None:
        if len(entries) == 1:
            tree[top][column : column + 2] = "+x" if entries == "1" else "x "
            return
        half = len(entries) // 2
        tree[top][column : column + 5] = "#v)-<"
        tree[top + half][column + 1 : column + 5] = "}--<"
        draw(top, column + 5, entries[:half])
        draw(top + half, column + 5, entries[half:])

    # The last input is tested first.
    draw(0, 1, "".join(table[int(f"{row:0{n}b}"[::-1], 2)] for row in range(1 << n)))
    tree[0][0] = "}"
    return "\n".join(grid + ["".join(line).rstrip() for line in tree])


ROUTES = {
    "tree": ("_laserfuck_pool", None),
    "one-pass lookup": ("_laserfuck_weighted", None),
    "snaked lookup": ("_laserfuck_snaked", None),
    "chunks": ("laserfuck_chunks", None),
    "signed weights": ("signed_sums", ()),
    "split": ("chained_lookups", ()),
    "state walk": ("walks", ()),
    "shared subtrees": ("shared.shared_laserfuck", None),
}
