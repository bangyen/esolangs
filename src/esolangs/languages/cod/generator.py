"""COD Boolean program generator: a read-mode decision tree on one wire.

Each node is a cod that reads its input bit at a top-edge ``...`` and
splits at a ``+``: the arm whose ``<`` test the bit passes survives and
sends a cod east along one wire row to the child.  The tree is laid out in
pre-order, each node's read column leftmost in its block and both children
east of it, so every cod travels east and no corridor crosses another.

A wire cod carries its target's code ``2h + 1 + second`` (h the target's
height).  Only ancestors' second-child cods cross a block, so every code
passing a node's tap exceeds the node's own: the tap's ``(`` x (k - 1)
maps code k to 1 and the U-trap ``)<(<(`` between two ``_`` valves passes
exactly 1 (leaving 0) and kills every larger value.  A consume
``( x k < ) x k`` past the tap kills the delivered cod.  Leaves put the
answer plus 1 on the wire, each tap kills those two values with
``(<(<))``, and the right edge subtracts 1 before ``---``.  An arm traps
its own 1, adds ``)`` x A for its child's code (or answer), and joins the
wire at a T ``+`` whose westward copy dies in ``) x A < ( x A``; a wire
cod leaking up an arm reaches the trap's exit valve nonzero and dies.

The page leaves cod meetings, crossings and every ``+`` but a T open
(interpreter Decisions); no cod here meets another, passes a cell with
both sides open, or meets a ``+`` other than a T, and only the reads and
``---`` touch an edge.

Size:
    14 rows by O(T) columns: a node of height h costs O(h) columns and
    there are T/2^h of them, so the area per entry tends to 666-680 cells.
    n=4 parity: 9,435 chars.

Decisions:
    A one-dimensional U-trap cannot kill both signs: away from 0 each round
    trip adds the same sum and ``<`` fires only at 0.  Leaf answers are
    therefore small (1 or 2) and taps kill them by gauntlet, rather than
    larger than every code, which cost O(n) columns a leaf and O(T n) area.
    The earlier read-mode tree (height Theta(n), area Theta(T log T)) and a
    two-wire layout both cross corridors.  A read takes the next input, so
    a node whose halves are equal still reads; both its arms then target
    one shared child.  Sharing a subtree between parents would break the
    order that keeps each tap one-sided.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["cod"]

_TRAP = ")<(<("
_GAUNTLET = "(<(<))"
_WIRE = 12
_HEIGHT = 14


def _code(height: int, second: int) -> int:
    """Return the wire value addressing a node of ``height``."""
    return 2 * height + 1 + second


def _layout(code: int | None, south: int, east: int) -> dict[str, int]:
    """Return a node block's columns relative to its left edge.

    ``code`` is the node's address (``None`` at the root); ``south`` and
    ``east`` are what its bit-1 and bit-0 arms add.
    """
    tap = 1
    if code is None:
        column = tap
        wire_end = tap
    else:
        column = tap + 1 + len(_GAUNTLET) + (code - 1) + 6
        wire_end = tap + 2 * code + 1
    split = column + 4
    south_join = max(split + 7 + south, wire_end + 2 * south + 2)
    east_drop = south_join + 2
    east_join = max(east_drop + 7 + east, south_join + 2 * east + 2)
    return {
        "tap": tap,
        "column": column,
        "split": split,
        "south_join": south_join,
        "east_drop": east_drop,
        "east_join": east_join,
        "width": east_join + 2,
    }


class _Tree:
    """The table's read tree, with equal halves sharing one child."""

    def __init__(self, truth_table: str, n: int) -> None:
        # ids[d][k] names the k-th block of 2**(n - d) entries, so equal
        # halves compare in O(1) and generation stays O(T).
        self.ids = subtree_ids(truth_table)
        self.n = n

    def children(self, height: int, index: int) -> list[tuple[int, int]]:
        """Return each child's index and code."""
        if height == 1:
            return []
        first = (2 * index, _code(height - 1, 0))
        below = self.ids[self.n - height + 1]
        if below[2 * index] == below[2 * index + 1]:
            return [first]
        return [first, (2 * index + 1, _code(height - 1, 1))]

    def adds(self, height: int, index: int) -> tuple[int, int]:
        """Return what the bit-1 and bit-0 arms add."""
        if height == 1:
            rows = self.ids[self.n]
            return rows[2 * index + 1] + 1, rows[2 * index] + 1
        kids = self.children(height, index)
        return kids[-1][1], kids[0][1]

    def width(self, height: int, index: int, code: int | None) -> int:
        """Return the columns of the block rooted at ``(height, index)``."""
        total = _layout(code, *self.adds(height, index))["width"]
        for child, child_code in self.children(height, index):
            total += self.width(height - 1, child, child_code)
        return total


class _Canvas:
    """The grid being drawn, node by node from the west."""

    def __init__(self, tree: _Tree, columns: int) -> None:
        self.tree = tree
        self.grid = [["~"] * columns for _ in range(_HEIGHT)]

    def put(self, r: int, c: int, text: str) -> None:
        for i, ch in enumerate(text):
            self.grid[r][c + i] = ch

    def water(self, r: int, c0: int, c1: int) -> None:
        row = self.grid[r]
        for c in range(c0, c1 + 1):
            if row[c] == "~":
                row[c] = " "

    def down(self, c: int, r0: int, r1: int) -> None:
        for r in range(r0, r1 + 1):
            if self.grid[r][c] == "~":
                self.grid[r][c] = " "

    def arm(self, top: int, add: int, join: int) -> None:
        """Trap a 1 falling from (8, top), add ``add``, join the wire."""
        self.grid[9][top] = "_"
        self.water(10, top, top + 6)
        self.put(10, top + 1, _TRAP)
        self.grid[9][top + 6] = "_"
        self.water(8, top + 6, join)
        self.put(8, top + 7, ")" * add)
        self.down(join, 9, _WIRE - 1)
        self.grid[_WIRE][join] = "+"
        self.put(_WIRE, join - (2 * add + 1), ")" * add + "<" + "(" * add)

    def tap(self, at: dict[str, int], code: int) -> None:
        """Lift the cod addressed ``code`` off the wire to its read column."""
        tap, column = at["tap"], at["column"]
        self.down(tap, 6, _WIRE - 1)
        self.grid[_WIRE][tap] = "+"
        self.water(6, tap, column - 6)
        self.put(6, tap + 1, _GAUNTLET + "(" * (code - 1))
        self.grid[7][column - 6] = "_"
        self.water(8, column - 6, column)
        self.put(8, column - 5, _TRAP)
        self.grid[7][column] = "_"
        self.down(column, 2, 6)
        self.put(_WIRE, tap + 1, "(" * code + "<" + ")" * code)

    def node(self, x0: int, height: int, index: int, code: int | None) -> int:
        """Draw one node at column ``x0``; return its width."""
        south, east = self.tree.adds(height, index)
        at = {k: x0 + v for k, v in _layout(code, south, east).items()}
        column, split = at["column"], at["split"]
        if code is None:
            self.grid[6][column] = ">"
            self.down(column, 2, 5)
        else:
            self.tap(at, code)
        # Pass the bottom dot of a top-edge column, as the truth-machine does.
        self.water(2, column, split)
        for r in range(3):
            self.grid[r][column + 2] = "."
        self.down(split, 2, 4)
        self.grid[4][split] = "+"
        self.grid[5][split] = "<"
        self.down(split, 5, 8)
        self.arm(split, south, at["south_join"])
        self.water(4, split + 1, at["east_drop"])
        self.put(4, split + 1, "(<))")
        self.down(at["east_drop"], 5, 8)
        self.arm(at["east_drop"], east, at["east_join"])
        return at["width"] - x0

    def place(self, x0: int, height: int, index: int, code: int | None) -> int:
        """Draw a node then its children east of it; return the block width."""
        used = self.node(x0, height, index, code)
        for child, child_code in self.tree.children(height, index):
            used += self.place(x0 + used, height - 1, child, child_code)
        return used


def cod(truth_table: str) -> str:
    """Build a COD program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    tree = _Tree(truth_table, n)
    columns = tree.width(n, 0, None) + 6
    canvas = _Canvas(tree, columns)
    canvas.place(1, n, 0, None)
    canvas.water(_WIRE, canvas.grid[_WIRE].index(")"), columns - 1)
    canvas.put(_WIRE, columns - 4, "(---")
    return "\n".join("".join(row) for row in canvas.grid)


def cod_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return cod(request.table)
