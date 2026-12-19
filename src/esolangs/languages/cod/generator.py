"""COD Boolean program generator: a read-mode decision tree on one wire.

Each node is a cod that reads its input bit at a top-edge ``...`` and
splits at a ``+``: the arm whose ``<`` test the bit passes survives.  The
tree is laid out in pre-order, each node's read column leftmost in its
block and both children east of it, so every cod travels east and no
corridor crosses another.  Bit 0 runs along row 4 straight into the first
child's read column; bit 1, a folded node's one child and every leaf
answer ride one wire row east.

A wire cod carries its target's code ``h + 2`` (h the target's height).
Only ancestors' second or folded children are addressed past a block, so
every code passing a node's tap exceeds the node's own: the tap's ``(`` x
(k - 1) maps code k to 1 and the U-trap ``)<(<(`` between two ``_`` valves
passes exactly 1 (leaving 0) and kills every larger value.  A consume
``( x k < ) x k`` past the tap kills the delivered cod.  Leaves put the
answer plus 1 on the wire, each tap's gauntlet kills those two values, and
the right edge subtracts 1 before ``---``.  An arm traps its own 1, adds
``)`` x A for its child's code (or answer), and joins the wire at a T
``+`` whose westward copy dies in ``) x A < ( x A``.

The page leaves cod meetings, crossings and every ``+`` but a T open
(interpreter Decisions); no cod here meets another, passes a cell with
both sides open, or meets a ``+`` other than a T, and only the reads and
``---`` touch an edge.

Size:
    12 rows by O(T) columns: a node of height h costs O(h) columns and
    there are T/2^h of them, so the area per entry tends to about 308
    cells.  n=4 parity: 4,499 chars.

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
_WIRE = 10
_HEIGHT = 12
_FAR = -(10**9)


def _code(height: int) -> int:
    """Return the wire value addressing a node of ``height``."""
    return height + 2


def _gauntlet(code: int) -> str:
    """Return the tap prefix killing leaf answers 1 and 2.

    Shifted by ``code - 1``, the trap already kills both at code 3 and
    kills 2 at code 4; below that a ``<`` would fire on 0, so each kill
    costs ``(<``.
    """
    return "" if code == 3 else "(<)" if code == 4 else "(<(<))"


def _layout(
    code: int | None, south: int, east: int | None, wire: int = _FAR
) -> dict[str, int]:
    """Return a node's columns relative to its read column's block.

    ``code`` is the node's address (``None`` at the root or a first child
    fed along row 4); ``south`` is what its bit-1 arm adds and ``east``
    what its bit-0 arm adds (``None`` when bit 0 feeds the first child
    directly).  ``wire`` is the first free wire column, relative.
    """
    if code is None:
        column = 0
    else:
        column = len(_gauntlet(code)) + code + 6
        wire = 2 * code + 1
    split = column + 4
    south_join = max(split + 7 + south, wire + 2 * south + 2)
    at = {"column": column, "split": split, "south_join": south_join}
    if east is None:
        at["width"] = south_join - 2
        return at
    at["east_drop"] = south_join + 2
    at["east_join"] = max(south_join + 9 + east, south_join + 2 * east + 2)
    at["width"] = at["east_join"] + 2
    return at


class _Tree:
    """The table's read tree; a node with equal halves has one child."""

    def __init__(self, truth_table: str, n: int) -> None:
        # ids[d][k] names the k-th block of 2**(n - d) entries, so equal
        # halves compare in O(1) and generation stays O(T).
        self.ids = subtree_ids(truth_table)
        self.n = n

    def folded(self, height: int, index: int) -> bool:
        below = self.ids[self.n - height + 1]
        return below[2 * index] == below[2 * index + 1]

    def adds(self, height: int, index: int) -> tuple[int, int | None]:
        """Return what the bit-1 and bit-0 arms add (``None``: row 4 feeds)."""
        if height == 1:
            rows = self.ids[self.n]
            return rows[2 * index + 1] + 1, rows[2 * index] + 1
        if self.folded(height, index):
            return _code(height - 1), _code(height - 1)
        return _code(height - 1), None


class _Canvas:
    """The grid being drawn, node by node from the west."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def put(self, r: int, c: int, text: str) -> None:
        for i, ch in enumerate(text):
            self.cells[r, c + i] = ch

    def water(self, r: int, c0: int, c1: int) -> None:
        for c in range(c0, c1 + 1):
            self.cells.setdefault((r, c), " ")

    def down(self, c: int, r0: int, r1: int) -> None:
        for r in range(r0, r1 + 1):
            self.cells.setdefault((r, c), " ")

    def arm(self, top: int, add: int, join: int) -> None:
        """Trap a 1 falling from (6, top), add ``add``, join the wire."""
        self.put(7, top, "_")
        self.water(8, top, top + 6)
        self.put(8, top + 1, _TRAP)
        self.put(7, top + 6, "_")
        self.water(6, top + 6, join)
        self.put(6, top + 7, ")" * add)
        self.down(join, 7, _WIRE - 1)
        self.put(_WIRE, join, "+")
        self.put(_WIRE, join - (2 * add + 1), ")" * add + "<" + "(" * add)

    def tap(self, x: int, code: int, column: int) -> None:
        """Lift the cod addressed ``code`` off the wire at ``x``."""
        self.down(x, 6, _WIRE - 1)
        self.put(_WIRE, x, "+")
        shift = _gauntlet(code) + "(" * (code - 1)
        self.water(6, x, x + len(shift) + 1)
        self.put(6, x + 1, shift)
        self.put(7, column - 6, "_")
        self.water(8, column - 6, column)
        self.put(8, column - 5, _TRAP)
        self.put(7, column, "_")
        self.down(column, 2, 6)
        self.put(_WIRE, x + 1, "(" * code + "<" + ")" * code)

    def node(
        self, tree: _Tree, x: int, height: int, index: int, code: int | None, wire: int
    ) -> dict[str, int]:
        """Draw one node with its block at ``x``; return its columns."""
        south, east = tree.adds(height, index)
        at = {k: x + v for k, v in _layout(code, south, east, wire - x).items()}
        column, split = at["column"], at["split"]
        if code is not None:
            self.tap(x, code, column)
        elif height == tree.n:
            self.put(6, column, ">")
            self.down(column, 2, 5)
        else:
            self.down(column, 2, 4)
        # Pass the bottom dot of a top-edge column, as the truth-machine does.
        self.water(2, column, split)
        for r in range(3):
            self.put(r, column + 2, ".")
        self.down(split, 2, 4)
        self.put(4, split, "+")
        self.put(5, split, "<")
        self.down(split, 5, 6)
        self.arm(split, south, at["south_join"])
        if east is None:
            # Bit 0 runs along row 4 into the first child's read column.
            self.water(4, split + 1, at["width"])
            self.put(4, split + 1, "(<")
        else:
            self.water(4, split + 1, at["east_drop"])
            self.put(4, split + 1, "(<))")
            self.down(at["east_drop"], 5, 6)
            self.arm(at["east_drop"], east, at["east_join"])
        return at

    def place(
        self, tree: _Tree, x: int, height: int, index: int, code: int | None, wire: int
    ) -> int:
        """Draw a node then its children east of it; return the block's end."""
        at = self.node(tree, x, height, index, code, wire)
        if height == 1:
            return at["width"]
        child = _code(height - 1)
        if tree.folded(height, index):
            return self.place(tree, at["width"], height - 1, 2 * index, child, _FAR)
        end = self.place(
            tree, at["width"], height - 1, 2 * index, None, at["south_join"]
        )
        return self.place(tree, end, height - 1, 2 * index + 1, child, _FAR)


def cod(truth_table: str) -> str:
    """Build a COD program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    canvas = _Canvas()
    # The wire starts at column 0 so no guard opens the west edge.
    columns = canvas.place(_Tree(truth_table, n), 1, n, 0, None, 0) + 6
    first = min(c for r, c in canvas.cells if r == _WIRE)
    canvas.water(_WIRE, first, columns - 1)
    canvas.put(_WIRE, columns - 4, "(---")
    grid = [["~"] * columns for _ in range(_HEIGHT)]
    for (r, c), ch in canvas.cells.items():
        grid[r][c] = ch
    return "\n".join("".join(row) for row in grid)


def cod_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return cod(request.table)
