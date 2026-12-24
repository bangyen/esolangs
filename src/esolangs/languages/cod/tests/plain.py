"""The simplest COD generator found: every node hangs from one wire.

Reads need the top edge and the print a side edge, so a drawn tree traps its
leaves; a wire that addresses each node by a small code does not.
"""


def plain(table: str) -> str:
    """Draw the decision tree in pre-order along a wire.

    A cod on the wire carries an answer plus 1, or a node's code: 3 for a bit-0
    child, which stands next, and one a level for a bit-1 child, which only
    deeper nodes precede.  At a ``+`` a copy also goes up, or back west, so a
    riser kills every value but its code, an arm every value, and the wire
    beside each the one value it must not pass on.
    """
    n = len(table).bit_length() - 1
    top = n + 2
    wire = 4 * top + 6
    cells: dict[tuple[int, int], str] = {}
    column = 0

    def along(ops: str) -> int:
        """Append ``ops`` to the wire; return the last one's column."""
        nonlocal column
        for op in ops:
            cells[wire, column] = op
            column += 1
        return column - 1

    def join(label: int) -> int:
        # The copy going back west holds the label, which this kills.
        return along(")" * label + "<" + "(" * label + "+")

    def down(at: int, ops: str) -> None:
        for row in range(3, wire):
            cells[row, at] = ops[row - 3 : row - 2] or " "

    def node(rows: str, code: int, height: int) -> None:
        nonlocal column
        # Water beside a riser would be a second way to swim.
        along(" ")
        start = column
        if code:
            along("+" + "(" * code + "<" + ")" * code)
            passes = "(" * top + "".join(
                ")" if value == code else "<)" for value in range(top, 0, -1)
            )
            down(start, passes.ljust(wire - 3)[::-1])
        half = len(rows) // 2
        labels = (3, height + 2) if height > 1 else (1 + int(rows[0]), 1 + int(rows[1]))
        zero, one = map(join, labels)
        for at in range(start, one + 1):
            cells[2, at] = " "
        cells[2, start] = " " if code else ">"
        for row in range(3):
            cells[row, start + 1] = "."
        cells[2, zero], cells[2, zero + 1] = "+<"
        kill = "<(" * top
        down(zero, "(<" + ")" * (labels[0] + top + 1) + kill)
        down(one, ")" * (labels[1] + top - 1) + kill)
        if height > 1:
            node(rows[:half], labels[0], height - 1)
            node(rows[half:], labels[1], height - 1)

    node(table, 0, n)
    along("(---")
    return "\n".join(
        "".join(cells.get((row, at), "~") for at in range(column))
        for row in range(wire + 2)
    )


ROUTES = {
    "shared blocks": ("_SHARED", 0),
    "reused codes": ("_Tree.windowed", None),
    "folded wire": ("_RISES", (0,)),
}
