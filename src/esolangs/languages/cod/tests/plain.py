"""The simplest linear COD generator: every node of the tree hangs from one wire.

Reads need the top edge and the print a side edge, so a drawn tree traps its
leaves; a wire that addresses each node by a small code does not.
"""


def plain(table: str) -> str:
    """Draw the decision tree in pre-order along a wire.

    A cod on the wire carries an answer plus 1, or the code of a bit-1 child:
    its height plus 2, which only deeper nodes precede.  A bit-0 child stands
    next, on row 2.  Each tap and each arm goes through a trap that passes 1.
    """
    wire = 9
    cells: dict[tuple[int, int], str] = {}

    def lay(path: list[tuple[int, int]], text: str) -> None:
        for at, cell in enumerate(path):
            cells[cell] = text[at] if at < len(text) else " "

    def steps(start: int, end: int) -> str:
        return (")" if end > start else "(") * abs(end - start)

    def rest(label: int) -> int:
        """The wire's offset where a label joins."""
        return -((label - 1) // 2)

    def trap(left: int) -> None:
        cells[5, left] = cells[5, left + 2] = "_"
        lay(
            [(6, left), (7, left), (7, left + 1), (7, left + 2), (6, left + 2)], ")<(<("
        )

    def arm(top: int, label: int, offset: int, column: int, text: str) -> int:
        """Send ``label`` from row 2 at ``top``; return its join's column.

        ``text`` is the wire's west of the join, killing the copy going back.
        """
        guard = label + 2 * rest(label)
        text += steps(offset, guard) + "<" + steps(guard, rest(label))
        # The first join has nothing west of it but the end.
        text = text if column else "-"
        ops = label + rest(label)
        join = max(top + max(4, ops - 3), column + len(text) + 1)
        lay([(3, top), (4, top)], "<")
        trap(top)
        path = [(4, c) for c in range(top + 2, join + 1)]
        lay(path + [(r, join) for r in range(5, wire)], ")" * ops)
        lay([(wire, c) for c in range(column + 1, join)], text)
        cells[wire, join] = "+"
        return join

    def node(rows: str, code: int, column: int, *, tapped: bool) -> int:
        """Draw a node east of the last join; return the next one's."""
        half = len(rows) // 2
        height = half.bit_length()
        south = height + 1 if height > 1 else 1 + int(rows[1])
        offset, text, split = rest(code), "", 3
        if tapped:
            # Kill the answers and lower codes, then bring this one to 1.
            lift = "<(<" + steps(-2, 1 - code)
            left = column + max(2, len(lift) - 5)
            cells[wire, column] = "+"
            path = [(r, column) for r in range(wire - 1, 4, -1)]
            lay(path + [(4, c) for c in range(column, left + 1)], lift)
            trap(left)
            lay([(r, left + 2) for r in (4, 3, 2)], "")
            offset, text = -code, steps(-1, -code) + "<"
            split = left - column + 4
        elif code:
            split = 2
        else:
            cells[2, 1] = ">"
        split += column
        for row in range(3):
            cells[row, split - 1] = "."
        cells[2, split] = "+"
        join = arm(split, south, offset, column, text)
        if height > 1:
            lay([(2, c) for c in range(split + 1, join + 1)], "(<")
            join = node(rows[:half], south, join, tapped=False)
            return node(rows[half:], south, join, tapped=True)
        lay([(2, c) for c in range(split + 1, join + 3)], "(<))")
        last = arm(join + 2, 1 + int(rows[0]), rest(south), join, "")
        leave = steps(rest(1 + int(rows[0])), -1)
        end = last + max(2, len(leave) + 1)
        lay([(wire, c) for c in range(last + 1, end)], leave)
        return end

    end = node(table, 0, 0, tapped=False)
    lay([(wire, end + at) for at in range(3)], "---")
    grid = [[" "] * (end + 3) for _ in range(wire + 2)]
    for r, c in cells:
        for y in range(max(0, r - 1), r + 2):
            for x in range(max(0, c - 1), min(end + 3, c + 2)):
                grid[y][x] = "~"
    for (r, c), mark in cells.items():
        grid[r][c] = mark
    return "\n".join("".join(row).rstrip() for row in grid)


ROUTES = {
    "constants": ("_is_constant", lambda _: False),
    "ignored inputs": ("_is_ignored", lambda *_: False),
    "folded wire": ("_FOLD", 0),
    "shared blocks": ("_cuts", ()),
    "reused codes": ("_Tree.windowed", None),
    "renumbered codes": ("_Tree.renumbered", None),
    "free west copies": ("_freed", lambda drawn, *_: drawn),
}
