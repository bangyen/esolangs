"""COD Boolean program generator: a read-mode decision tree on one wire.

Each node is a cod that reads its input bit at a top-edge ``...`` and
splits at a ``+``: the arm whose ``<`` test the bit passes survives.  The
tree is laid out in pre-order, each node leftmost in its block and both
children east of it, so every cod travels east and no corridor crosses
another.  A node splits on its read row, so bit 0 runs along row 2 straight
through the first child's read dot; bit 1 and every answer ride one wire
row east.

An input a node ignores needs no split: its cod swims over the read dot and
on to the next, which overwrites the bit.  A constant subtable of height h
splits before its h reads: one copy lands on the dots and dies on ``-``, and
the other, its value still known, takes the one arm.

A wire cod carries a label plus the wire's offset there, the sum of the ops
west of it.  A label is its target's code ``h + 2`` (h the target's height)
or an answer plus 1.  Only ancestors' second or folded children are
addressed past a block, so every code passing a node's tap exceeds the
node's own.  A tap stands at offset -1: ``<(<`` kills the answers, ``(``
brings its code to 1, and the U-trap ``)<(<(`` under two ``_`` valves passes
exactly 1 (leaving 0) and kills every larger value.  An arm traps its own 1,
adds its label and the offset, and joins at a T ``+``.

An op adds the same amount whichever way a cod swims, so a ``<`` where the
offset is -k kills the code k a tap has delivered, and the westward copy of
label a from a join at offset f dies at a ``<`` where the offset is a + 2f.
Joins rest at the lowest offset keeping every copy up an arm at 2 or more,
which keeps those two offsets close; the risers carry ops at no width.

The page leaves cod meetings, crossings and every ``+`` but a T open
(interpreter Decisions); no cod here meets another, passes a cell with
both sides open, or meets a ``+`` other than a T, and only the reads and
``---`` touch an edge.

Size:
    10 rows by O(T) columns: a node of height h costs O(h) columns and
    there are at most T/2^h of them, so the area per entry tends to about
    168 cells at worst.  n=4 parity: 2,509 chars; and: 979 chars.

Decisions:
    A one-dimensional U-trap cannot kill both signs: away from 0 each round
    trip adds the same sum and ``<`` fires only at 0.  Leaf answers are
    therefore small (1 or 2) and taps kill them on the way up, rather than
    larger than every code, which cost O(n) columns a leaf and O(T n) area.
    The earlier read-mode tree (height Theta(n), area Theta(T log T)) and a
    two-wire layout both cross corridors.  Sharing a subtree between parents
    would break the order that keeps each tap one-sided.
"""

from typing import Literal, NamedTuple

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["cod"]

_TRAP = ")<(<("
_WIRE = 8
_HEIGHT = 10
#: The wire's offset at every tap: the answers 1 and 2 arrive as 0 and 1.
_TAP = -1
#: Columns from a trap's first to a join: the trap, a wall, the join.  Its
#: cells from the exit corner to the wire hold six ops.
_ARM = 6

#: How a node's cod arrives: the start, its parent's row 2, or the wire.
type _Feed = Literal["start", "row", "wire"]


def _code(height: int) -> int:
    """Return the label addressing a node of ``height``."""
    return height + 2


def _rest(label: int) -> int:
    """Return the offset at a join of ``label``.

    A copy of any label c >= 1 turning up the arm reaches its trap with
    c + label + 2 * offset, which must be 2 or more.
    """
    return -((label - 1) // 2)


def _ops(start: int, stops: list[int], end: int) -> str:
    """Return the ops taking the offset through a ``<`` at each stop."""
    text = ""
    for stop in stops:
        text += (")" if stop > start else "(") * abs(stop - start) + "<"
        start = stop
    return text + (")" if end > start else "(") * abs(end - start)


class _Layout(NamedTuple):
    """A node's columns east of its origin, and the ops west of its joins.

    The origin is the column of the last T before the node's own joins: its
    tap, its parent's bit-1 join (fed along row 2) or the west edge.
    """

    split: int
    south: int
    south_ops: str
    #: The bit-0 arm's drop and join; a row-fed first child has neither.
    east: int | None
    east_ops: str
    #: From this origin to the next node's, and the ops west of its tap.
    width: int
    tap_ops: str = ""


def _layout(
    height: int, feed: _Feed, south: int, east: int | None, ignored: int = 0
) -> _Layout:
    """Lay out a node whose arms carry the labels ``south`` and ``east``.

    ``height`` is the height it is addressed by; ``ignored`` reads precede
    its own.
    """
    code = _code(height)
    rest = _rest(south)
    guard = south + 2 * rest
    if feed == "wire":
        split = _fall(code) + _ARM
        ops = _ops(_TAP, [-code, guard], rest)
    elif feed == "row":
        split = 2
        ops = _ops(_rest(code), [guard], rest)
    else:
        split = 3
        ops = _ops(guard, [guard], rest)
    split += ignored
    join = max(split + max(_ARM, south + rest), len(ops) + 1)
    if east is None:
        return _Layout(split, join, ops, None, "", join)
    end = _rest(east)
    east_ops = _ops(rest, [east + 2 * end], end)
    last = join + max(2 + max(_ARM, east + end), len(east_ops) + 1)
    tap_ops = _ops(end, [], _TAP)
    width = last + max(2, len(tap_ops) + 1)
    return _Layout(split, join, ops, last, east_ops, width, tap_ops)


def _constant_layout(height: int, feed: _Feed, label: int) -> _Layout:
    """Lay out a constant subtable's one arm, clear of its reads' ``-``."""
    at = _layout(height, feed, label, None)
    tap_ops = _ops(_rest(label), [], _TAP)
    width = max(at.south + max(2, len(tap_ops) + 1), at.split + height)
    return at._replace(width=width, tap_ops=tap_ops)


def _lift(code: int) -> str:
    """Return a tap's ops: kill the answers, then bring ``code`` to 1."""
    return "<(<" + "(" * (code - 3)


def _fall(code: int) -> int:
    """Return the columns from a tap to its trap; its riser holds four ops."""
    return max(2, len(_lift(code)) - 4)


class _Tree:
    """The table's read tree, its equal halves and constants interned."""

    def __init__(self, truth_table: str, n: int) -> None:
        # ids[d][k] names the k-th block of 2**(n - d) entries, 0 or 1 when
        # constant, so both tests are O(1) and generation stays O(T).
        self.ids = subtree_ids(truth_table)
        self.n = n

    def constant(self, height: int, index: int) -> int | None:
        """Return the one answer of a constant subtable, else ``None``."""
        name = self.ids[self.n - height][index]
        return name if name < 2 else None

    def folded(self, height: int, index: int) -> bool:
        below = self.ids[self.n - height + 1]
        return below[2 * index] == below[2 * index + 1]

    def labels(self, height: int, index: int) -> tuple[int, int | None]:
        """Return the bit-1 and bit-0 arms' labels (``None``: row 2 feeds)."""
        if height == 1:
            rows = self.ids[self.n]
            return rows[2 * index + 1] + 1, rows[2 * index] + 1
        return _code(height - 1), None


class _Canvas:
    """The grid being drawn, node by node from the west."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def lay(self, path: list[tuple[int, int]], text: str) -> None:
        """Open ``path`` as water, its first cells holding ``text``."""
        for i, cell in enumerate(path):
            self.cells[cell] = text[i] if i < len(text) else " "

    def wire(self, start: int, join: int, ops: str) -> None:
        """Run the wire from past ``start`` to a T at ``join``."""
        self.lay([(_WIRE, c) for c in range(start + 1, join)], ops)
        self.cells[_WIRE, join] = "+"

    def trap(self, left: int) -> None:
        """Sieve 1 out as 0 between valves at ``left`` and its right end."""
        self.cells[5, left] = self.cells[5, left + 4] = "_"
        self.lay([(6, left + i) for i in range(5)], _TRAP)

    def arm(self, top: int, label: int, join: int, drop: str = "<") -> None:
        """Run ``drop`` on a cod falling at ``top``; send ``label`` to the wire."""
        self.lay([(3, top), (4, top)], drop)
        self.sieve(top, label, join)

    def sieve(self, top: int, label: int, join: int) -> None:
        """Draw an arm from its trap's west valve at ``top`` to its join."""
        self.trap(top)
        path = [(4, c) for c in range(top + 4, join + 1)]
        self.lay([*path, (5, join), (6, join), (7, join)], ")" * (label + _rest(label)))

    def tap(self, x: int, code: int) -> None:
        """Lift the cod labelled ``code`` off the wire at ``x`` to row 2."""
        self.cells[_WIRE, x] = "+"
        left = x + _fall(code)
        path = [(4, c) for c in range(x, left + 1)]
        self.lay([(7, x), (6, x), (5, x), *path], _lift(code))
        self.trap(left)
        self.lay([(r, left + 4) for r in (4, 3, 2)], "")

    def reads(self, columns: range) -> None:
        """Open a read dot on row 2 in each column."""
        for c in columns:
            for r in range(3):
                self.cells[r, c] = "."

    def gap(self, start: int, stop: int, ops: str) -> None:
        """Run the wire between a block's last join and the next origin."""
        self.lay([(_WIRE, c) for c in range(start + 1, stop)], ops)

    def constant(self, x: int, height: int, answer: int, feed: _Feed) -> int:
        """Draw a constant subtable from ``x``; return the next origin."""
        label = answer + 1
        at = _constant_layout(height, feed, label)
        split, join = x + at.split, x + at.south
        if feed == "wire":
            # The trap's riser splits: north to the reads, east to the arm.
            self.tap(x, _code(height))
            first = split - 1
            self.cells[4, first - 1] = "+"
            self.lay([(4, first), (4, split)], ")")
            self.sieve(split, label, join)
        else:
            # Bit 0 comes along row 2 as -1; the program starts at 0.
            first = split + 1
            if feed == "start":
                self.cells[2, 1] = ">"
            self.cells[2, split - 1] = " "
            self.cells[2, split] = "+"
            self.arm(split, label, join, ")" if feed == "start" else "))")
        self.reads(range(first, first + height))
        self.cells[2, first + height] = "-"
        self.wire(x, join, at.south_ops)
        self.gap(join, x + at.width, at.tap_ops)
        return x + at.width

    def node(
        self, tree: _Tree, x: int, height: int, index: int, feed: _Feed, ignored: int
    ) -> int:
        """Draw one node from its origin ``x``; return the next node's origin.

        ``ignored`` folded ancestors are read on its way in.
        """
        south, east = tree.labels(height, index)
        code = height + ignored
        at = _layout(code, feed, south, east, ignored)
        split, join = x + at.split, x + at.south
        if feed == "wire":
            self.tap(x, _code(code))
        elif feed == "start":
            self.cells[2, 1] = ">"
        self.reads(range(split - 1 - ignored, split))
        self.cells[2, split] = "+"
        self.wire(x, join, at.south_ops)
        self.arm(split, south, join)
        # Bit 0 runs along row 2, into the first child's read dot or an arm.
        drop = join + 2
        if east is None or at.east is None:
            self.lay([(2, c) for c in range(split + 1, drop - 1)], "(<")
        else:
            self.lay([(2, c) for c in range(split + 1, drop + 1)], "(<))")
            self.wire(join, x + at.east, at.east_ops)
            self.arm(drop, east, x + at.east)
            self.gap(x + at.east, x + at.width, at.tap_ops)
        return x + at.width

    def place(self, tree: _Tree, x: int, height: int, index: int, feed: _Feed) -> int:
        """Draw a node then its children east of it; return the next origin."""
        answer = tree.constant(height, index)
        if answer is not None:
            return self.constant(x, height, answer, feed)
        ignored = 0
        while tree.folded(height, index):
            height, index, ignored = height - 1, 2 * index, ignored + 1
        x = self.node(tree, x, height, index, feed, ignored)
        if height == 1:
            return x
        x = self.place(tree, x, height - 1, 2 * index, "row")
        return self.place(tree, x, height - 1, 2 * index + 1, "wire")


def cod(truth_table: str) -> str:
    """Build a COD program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    canvas = _Canvas()
    # The wire past the last join already takes 1 off the answer's label.
    end = canvas.place(_Tree(truth_table, n), 0, n, 0, "start")
    canvas.lay([(_WIRE, end + i) for i in range(3)], "---")
    grid = [["~"] * (end + 3) for _ in range(_HEIGHT)]
    for (r, c), ch in canvas.cells.items():
        grid[r][c] = ch
    return "\n".join("".join(row) for row in grid)


def cod_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return cod(request.table)
