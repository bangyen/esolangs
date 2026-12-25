"""COD Boolean program generator: a read-mode decision diagram on one wire.

Each node is a cod that reads its input bit at a top-edge ``...`` and
splits at a ``+``: the arm whose ``<`` test the bit passes survives.  The
tree is laid out in pre-order, each node leftmost in its block and both
children east of it, so every cod travels east and no corridor crosses
another.  A node splits on its read row, so bit 0 runs along row 2 straight
through the first child's read dot; bit 1 and every answer ride one wire
row east.

Subtables of ``cut`` inputs are not drawn in the tree.  Each distinct one
stands once, east of it, and the arms above send its code.  Every cut of at
most ``_SHARED`` blocks races the plain tree ([ablations.shared_blocks]).

A wire-fed block kills its own code just east of its tap, so a label lives
only from its join to its target's tap.  With every subtable under the root
shared, :meth:`_Tree.windowed` gives a block the least code no tap in that
stretch holds: a table symmetric in its inputs has about n^2/2 blocks and
codes of at most n + 3 (n=12 middle band: 74 -> 12, 42,985 -> 16,775 chars).

An input a node ignores needs no split: its cod swims over the read dot and
on to the next, which overwrites the bit.  A constant subtable of height h
splits before its h reads: one copy lands on the dots and dies on ``-``, and
the other, its value still known, takes the one arm.

A wire cod carries a label plus the wire's offset there, the sum of the ops
west of it.  A label is its target's code or an answer plus 1.  A tap has to
tell its code from the others that pass it: the U-trap ``)<(<(`` under two
``_`` valves passes exactly 1 (leaving 0) and kills every larger value, so
the tap brings its code to 1, and a ``<`` on the way kills each smaller one.
An arm traps its own 1, adds its label and the offset, and joins at a T ``+``.

Codes are spelled in unary, so the most used are the smallest
(:meth:`_Tree.number`): first the tree's lowest levels, whose taps only
larger codes pass, then the shared blocks, the most used first, and last the
few nodes of the levels above, whose taps kill every shared code.  An answer
would take the two smallest labels on every tap it passes, so a cut tree
sends none: its constants too address a shared block.

An op adds the same amount whichever way a cod swims, so a ``<`` where the
offset is -k kills the code k a tap has delivered, and the westward copy of
label a from a join at offset f dies at a ``<`` where the offset is a + 2f.
Joins rest at the lowest offset keeping every copy up an arm at 2 or more,
which keeps those two offsets close, and the tree's taps stand near them; the
risers carry ops at no width.  Every tap of the tree kills a shared block's
label, so its westward copy needs no ``<``: it runs on to a ``-`` at the wire's
west end (:func:`_freed`), and the wire stays level over those joins.  The wire's
own ops fold up into a row put under the traps.

The page leaves cod meetings, crossings and every ``+`` but a T open
(interpreter Decisions); no cod here meets another, passes a cell with
both sides open, or meets a ``+`` other than a T, and only the reads and
``---`` touch an edge.  Only waves beside water, corners included, are
drawn; the rest of the rectangle is sealed water, spaces.

Size:
    12 rows by O(T) columns, 43 to 50 cells an entry on random tables from
    n=10 to 14.  n=4 parity: 1,477 chars; and: 865 chars.

Decisions:
    A one-dimensional U-trap cannot kill both signs: away from 0 each round
    trip adds the same sum and ``<`` fires only at 0.  Leaf answers are
    therefore small (1 or 2) and taps kill them on the way up, rather than
    larger than every code, which cost O(n) columns a leaf and O(T n) area.
    The earlier read-mode tree (height Theta(n), area Theta(T log T)) and a
    two-wire layout both cross corridors.
"""

from collections import Counter
from itertools import count
from typing import Literal, NamedTuple

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["cod"]

_TRAP = ")<(<("
#: The highest row the wire uses; it lies ``_FOLD`` rows further down.
_WIRE = 9
#: Rows under the traps for the wire to fold up into.
_FOLD = 1
#: Ticks a trap's lap takes, which brings the value down by 1.
_LAP = 6
#: Shared blocks allowed, which keeps every label, and so a trap's laps, O(n).
_SHARED = 64
#: The wire's offset at the print, and at a tap answers pass: they come as 0 and 1.
_TAP = -1
#: Columns from a trap's first to a join: the trap, a wall, the join.  Its
#: cells from the exit corner to the wire hold ``_ARM + 3 + _FOLD`` ops.
_ARM = 4
#: How a node's cod arrives: the start, its parent's row 2, or the wire.
type _Feed = Literal["start", "row", "wire"]


class _Block(NamedTuple):
    """One node, or one constant subtable with its ``reads``."""

    #: The label addressing it, its parent's bit-1 label if fed along row 2.
    code: int
    feed: _Feed
    #: The labels its bit-1 and bit-0 arms send (``None``: row 2 feeds).
    south: int
    east: int | None
    #: Folded ancestors, read on the way in.
    ignored: int = 0
    reads: int = 0
    #: The wire's offset at the origin and at the next block's tap.
    enter: int = _TAP
    leave: int = _TAP
    #: The smaller labels passing its tap, and the least passing its joins.
    kills: tuple[int, ...] = (1, 2)
    least: int = 1
    #: The lowest offset at its joins.
    floor: int = -_SHARED
    #: Whether the west copies its joins send run on to the wire's end.
    free: bool = False

    def rest(self, label: int) -> int:
        """Return the offset at a join of ``label``.

        A copy of a passing label c turning up the arm reaches its trap with
        c + label + 2 * offset, which must be 2 or more.  The arm adds label +
        offset in ``)``, so that is at least 0: a low label under an upper
        block, whose passing labels are all large, would ask for less.
        """
        return max(self.floor, -min(label, (label + self.least - 2) // 2))

    @property
    def lift(self) -> str:
        """The tap's ops: kill the smaller labels, then bring the code to 1."""
        return _ops(self.enter, [-label for label in self.kills], 1 - self.code)

    @property
    def fall(self) -> int:
        """The columns from the tap to its trap; its riser holds the rest."""
        return max(2, len(self.lift) - 5 - _FOLD)


def _ops(start: int, stops: list[int], end: int) -> str:
    """Return the ops taking the offset through a ``<`` at each stop."""
    text = ""
    for stop in stops:
        text += (")" if stop > start else "(") * abs(stop - start) + "<"
        start = stop
    return text + (")" if end > start else "(") * abs(end - start)


def _span(text: str, least: int) -> int:
    """Return the fewest columns, at least ``least``, whose wire holds ``text``.

    A fold takes three columns and a wall, and adds ``2 * _FOLD`` cells.
    """
    width = least
    while width - 1 + 2 * _FOLD * ((width - 2) // 4) < len(text):
        width += 1
    return width


class _Layout(NamedTuple):
    """A block's columns east of its origin, and the ops west of its joins.

    The origin is the column of the last T before the block's own joins: its
    tap, its parent's bit-1 join (fed along row 2) or the west edge.
    """

    split: int
    south: int
    south_ops: str
    #: The bit-0 arm's join; a row-fed first child has none.
    east: int | None
    east_ops: str
    #: From this origin to the next block's, and the ops west of its tap.
    width: int
    tap_ops: str = ""


def _layout(block: _Block) -> _Layout:
    """Lay out a block over the wire."""
    label, other = block.south, block.east
    rest = block.rest(label)
    guards = [] if block.free else [label + 2 * rest]
    if block.feed == "wire":
        split = block.fall + _ARM
        ops = _ops(block.enter, [-block.code, *guards], rest)
    elif block.feed == "row":
        split = 2
        ops = _ops(block.enter, guards, rest)
    else:
        split = 3
        # Any copy that comes this far west dies.
        ops = "-"
    split += block.ignored
    join = _span(ops, split + max(_ARM, label + rest - 3 - _FOLD))
    if other is None and not block.reads:
        return _Layout(split, join, ops, None, "", join)
    last, east, east_ops = join, None, ""
    if other is not None:
        end = block.rest(other)
        guards = [] if block.free else [other + 2 * end]
        east_ops = _ops(rest, guards, end)
        rest = end
        last += _span(east_ops, 2 + max(_ARM, other + end - 3 - _FOLD))
        east = last
    tap_ops = _ops(rest, [], block.leave)
    # A constant's one arm clears its reads' ``-``.
    width = max(last + _span(tap_ops, 2), split + block.reads)
    return _Layout(split, join, ops, east, east_ops, width, tap_ops)


def _is_constant(name: int) -> bool:
    return name < 2


def _is_ignored(zero: int, one: int) -> bool:
    return zero == one


class _Tree:
    """The table's read tree, its equal halves and constants interned."""

    def __init__(self, truth_table: str, n: int) -> None:
        # ids[d][k] names the k-th block of 2**(n - d) entries, 0 or 1 when
        # constant, so both tests are O(1) and generation stays O(T).
        self.ids = subtree_ids(truth_table)
        self.n = n

    def halves(self, height: int, index: int) -> tuple[int, int]:
        """Return the names of a subtable's bit-0 and bit-1 halves."""
        below = self.ids[self.n - height + 1]
        return below[2 * index], below[2 * index + 1]

    def blocks(
        self, cut: int, *, answers: bool = False, deep: bool = False
    ) -> list[_Block] | None:
        """Return the drawing west to east, or ``None`` past ``_SHARED``.

        Subtables of ``cut`` inputs are shared, and with ``deep`` every one
        they reach, however many.  With ``answers`` the tree's constants send
        their answer, as a whole tree's leaves do.
        """
        answers = answers or not cut
        drawn: list[_Block] = []
        #: Per shared height, each name's first index and its uses.
        first: list[dict[int, int]] = [{} for _ in range(cut + 1)]
        uses: list[Counter[int]] = [Counter() for _ in range(cut + 1)]
        codes: dict[tuple[int, int], int] = {}

        def place(
            height: int, index: int, feed: _Feed, code: int, *, tree: bool
        ) -> None:
            """Draw a subtable; ``tree`` if it stands above the cut."""
            name = self.ids[self.n - height][index]
            if _is_constant(name) and tree and not answers:
                first[cut].setdefault(name, index << (height - cut))
                uses[cut][name] += 1
                later.append((len(drawn), cut + 1, (name, name)))
                drawn.append(_Block(code, feed, 0, None, 0, height - cut))
                return
            if _is_constant(name):
                drawn.append(_Block(code, feed, name + 1, None, 0, height))
                return
            ignored = 0
            halves = self.halves(height, index)
            last = cut + 1 if tree else 1
            while height > last and _is_ignored(*halves):
                height, index, ignored = height - 1, 2 * index, ignored + 1
                halves = self.halves(height, index)
            if height == 1:
                zero, one = halves
                drawn.append(_Block(code, feed, one + 1, zero + 1, ignored))
            elif height == cut + 1 if tree else deep:
                # The labels are named once every use is counted.
                for at, half in enumerate(halves, 2 * index):
                    first[height - 1].setdefault(half, at)
                    uses[height - 1][half] += 1
                later.append((len(drawn), height, halves))
                drawn.append(_Block(code, feed, 0, 0, ignored))
            else:
                child = height + 1 - (cut if tree else 0)
                drawn.append(_Block(code, feed, child, None, ignored))
                place(height - 1, 2 * index, "row", child, tree=tree)
                place(height - 1, 2 * index + 1, "wire", child, tree=tree)

        later: list[tuple[int, int, tuple[int, int]]] = []
        place(self.n, 0, "start", 0, tree=True)
        code = top = max(self.n + 1 - cut, cut + 1)
        tree_blocks = len(drawn)
        for height in range(cut, 0, -1):
            if not deep and len(codes) + len(uses[height]) > _SHARED:
                return None
            for name, _ in uses[height].most_common():
                code += 1
                codes[height, name] = code
                place(height, first[height][name], "wire", code, tree=False)
        for at, height, (zero, one) in later:
            drawn[at] = drawn[at]._replace(
                south=codes[height - 1, one],
                east=None if drawn[at].reads else codes[height - 1, zero],
            )
        if answers:
            return _chain(drawn)
        return self.number(drawn[:tree_blocks], drawn[tree_blocks:], cut, top)

    def renumbered(self, cut: int) -> list[_Block] | None:
        """Share at ``cut``, the constants too, and give the most used least codes."""
        return self.blocks(cut)

    def windowed(self) -> list[_Block] | None:
        """Share every subtable under the root, coded by its label's stretch.

        A label passes the taps between its join and its target's, so a
        block takes the least code none of the taps east of its westmost
        emitter holds, and a tap kills the smaller labels that pass it and
        the answers.  ``None`` if a stretch holds more than ``_SHARED`` taps,
        which keeps every code, and so a trap's laps, at most ``_SHARED + 3``.
        """
        drawn = self.blocks(self.n - 1, answers=True, deep=True)
        if not drawn or any(block.feed != "wire" for block in drawn[1:]):
            return None
        at = {block.code: i for i, block in enumerate(drawn) if i}
        sends = [
            [at[label] for label in (block.south, block.east) if label in at]
            for block in drawn
        ]
        west = list(range(len(drawn)))
        for i, targets in enumerate(sends):
            for j in targets:
                west[j] = min(west[j], i)
        if any(j - i - 1 > _SHARED for j, i in enumerate(west)):
            return None
        code = [0] * len(drawn)
        for j in range(1, len(drawn)):
            held = {code[k] for k in range(west[j] + 1, j)}
            code[j] = next(c for c in count(3) if c not in held)
        passing: list[set[int]] = [set() for _ in drawn]
        for i, targets in enumerate(sends):
            for j in targets:
                for k in range(i + 1, j):
                    passing[k].add(code[j])

        def local(label: int) -> int:
            return code[at[label]] if label in at else label

        out = []
        for k, block in enumerate(drawn):
            east = None if block.east is None else local(block.east)
            sent = block._replace(south=local(block.south), east=east)
            if k:
                kills = {1, 2} | {label for label in passing[k] if label < code[k]}
                sent = sent._replace(code=code[k], kills=tuple(sorted(kills)))
            out.append(sent)
        return _chain(out)

    def number(
        self, tree: list[_Block], shared: list[_Block], cut: int, top: int
    ) -> list[_Block]:
        """Renumber a tree that sends no answer, and offset its taps.

        Its levels above the cut are coded from 3 and the shared blocks past
        ``top``.  As many levels as the shared blocks' count has bits keep the
        smallest codes, and the wire is as far below 0 at the tree's taps;
        within 2% of the best of every such pair from n=6, but for AND's few
        blocks (notes: swept at n = 5..12).
        """
        count = len({b.code for b in shared if b.code > top})
        kept = min(self.n - cut - 1, count.bit_length())
        start = max(kept, cut + 1) + 1
        floor = -max(kept, count // 2)

        def code(label: int) -> int:
            if label > top:
                return label - top - 1 + start
            level = label - 2
            return level if level <= kept else level - kept + start + count - 1

        drawn = []
        for block in tree:
            at = code(block.code)
            upper = at >= start
            drawn.append(
                block._replace(
                    code=at,
                    south=code(block.south),
                    east=None if block.east is None else code(block.east),
                    enter=floor,
                    floor=floor,
                    kills=tuple(range(start, at)),
                    # Past a wire-fed block go its ancestors' codes alone.
                    least=start if upper else at + (block.feed == "wire"),
                )
            )
        for block in shared:
            # Its own blocks' codes and the answers are ``top`` or less.
            east = block.east
            drawn.append(
                block._replace(
                    code=block.code if block.code <= top else code(block.code),
                    south=block.south if block.south <= top else code(block.south),
                    east=east if east is None or east <= top else code(east),
                )
            )
        return _freed(_chain(drawn), start, start + count)


def _chain(drawn: list[_Block]) -> list[_Block]:
    """Carry the wire's offset from each block to the next."""
    out: list[_Block] = []
    for block in drawn:
        enter = block.enter
        if block.feed == "row":
            enter = out[-1].rest(out[-1].south)
        elif out:
            out[-1] = out[-1]._replace(leave=enter)
        out.append(block._replace(enter=enter))
    return out


def _freed(drawn: list[_Block], start: int, stop: int) -> list[_Block]:
    """Let the west copies of labels ``start`` to ``stop - 1`` run to the wire's end.

    An op adds the same either way, so a tap ``k`` below the join sees the label
    ``2 * k`` larger; under ``stop`` it is still one that every tap kills.  A
    copy may not enter a trap that holds another.  The last there turned in as
    the cod swam east to a tap: a copy of value v stays v laps, and the one
    that comes back has swum every column between twice, and up to row 2 and down.
    """
    out: list[_Block] = []
    # Ticks, a column counting 2: when each trap so far is empty of a label 0,
    # and when all are of the labels tapped so far.
    x = clear = due = 0
    for block in drawn:
        at = _layout(block._replace(free=True))
        labels = [label for label in (block.south, block.east) if label is not None]
        seen = [label + 2 * (block.rest(label) - block.floor) for label in labels]
        if block.feed == "wire":
            due = max(due, clear + _LAP * block.code)
        if (
            block.code not in range(start, stop)
            and min(labels) >= start
            and max(seen) < stop
            and due <= 2 * (x + at.south + _WIRE + _FOLD + 2)
        ):
            out.append(block._replace(free=True))
        else:
            at = _layout(block)
            out.append(block)
        # A label's way from the wire to a trap, and its laps there.
        rise = _WIRE + _FOLD - 3
        if block.feed == "wire":
            laps = 2 - block.code
            clear = max(clear, 2 * x + rise + block.fall + _LAP * laps)
        west = at.split
        for label, join in zip(labels, (at.south, at.east), strict=False):
            if join is not None:
                laps = label + 2 * block.rest(label) - 1
                clear = max(clear, 2 * (x + join) + rise + join - west + _LAP * laps)
                west = join
        x += at.width
    return out


class _Canvas:
    """The grid being drawn, block by block from the west."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}
        self.wire = _WIRE + _FOLD

    def lay(self, path: list[tuple[int, int]], text: str) -> None:
        """Open ``path`` as water, its first cells holding ``text``."""
        for i, cell in enumerate(path):
            self.cells[cell] = text[i] if i < len(text) else " "

    def run(self, start: int, stop: int, ops: str) -> None:
        """Run the wire between two columns, folded as often as ``ops`` needs."""
        path: list[tuple[int, int]] = []
        c = start + 1
        room = stop - c
        while room < len(ops):
            path += [(self.wire, c)]
            path += [(r, c + 1) for r in range(self.wire, _WIRE - 1, -1)]
            path += [(_WIRE, c + 2)]
            path += [(r, c + 3) for r in range(_WIRE, self.wire + 1)]
            c += 4
            room += 2 * _FOLD
        self.lay([*path, *((self.wire, at) for at in range(c, stop))], ops)

    def trap(self, left: int) -> None:
        """Sieve 1 out as 0 between valves at ``left`` and ``left + 2``."""
        self.cells[5, left] = self.cells[5, left + 2] = "_"
        path = [(6, left), (7, left), (7, left + 1), (7, left + 2), (6, left + 2)]
        self.lay(path, _TRAP)

    def arm(self, top: int, ops: int, join: int, drop: str = "<") -> None:
        """Run ``drop`` on a cod falling at ``top``; add ``ops`` up to the wire."""
        self.lay([(3, top), (4, top)], drop)
        self.sieve(top, ops, join)

    def sieve(self, top: int, ops: int, join: int) -> None:
        """Draw an arm from its trap's west valve at ``top`` to its join."""
        self.trap(top)
        path = [(4, c) for c in range(top + 2, join + 1)]
        path += [(r, join) for r in range(5, self.wire)]
        self.lay(path, ")" * ops)
        self.cells[self.wire, join] = "+"

    def tap(self, x: int, block: _Block) -> None:
        """Lift the cods with the block's code to row 2."""
        self.cells[self.wire, x] = "+"
        left = x + block.fall
        path = [(r, x) for r in range(self.wire - 1, 4, -1)]
        self.lay([*path, *((4, c) for c in range(x, left + 1))], block.lift)
        self.trap(left)
        self.lay([(r, left + 2) for r in (4, 3, 2)], "")

    def reads(self, columns: range) -> None:
        """Open a read dot on row 2 in each column."""
        for c in columns:
            for r in range(3):
                self.cells[r, c] = "."

    def block(self, x: int, block: _Block) -> int:
        """Draw one block from its origin ``x``; return the next's."""
        at = _layout(block)
        split, join = x + at.split, x + at.south
        south = block.south + block.rest(block.south)
        if block.feed == "wire":
            self.tap(x, block)
        elif block.feed == "start":
            self.cells[2, 1] = ">"
        self.run(x, join, at.south_ops)
        if block.reads:
            self.constant(split, join, block, south)
            self.run(join, x + at.width, at.tap_ops)
            return x + at.width
        self.reads(range(split - 1 - block.ignored, split))
        self.cells[2, split] = "+"
        self.arm(split, south, join)
        # Bit 0 runs along row 2, into the first child's read dot or an arm.
        drop = join + 2
        if block.east is None or at.east is None:
            self.lay([(2, c) for c in range(split + 1, drop - 1)], "(<")
        else:
            self.lay([(2, c) for c in range(split + 1, drop + 1)], "(<))")
            self.run(join, x + at.east, at.east_ops)
            self.arm(drop, block.east + block.rest(block.east), x + at.east)
            self.run(x + at.east, x + at.width, at.tap_ops)
        return x + at.width

    def constant(self, split: int, join: int, block: _Block, ops: int) -> None:
        """Draw a constant subtable's reads and its one arm."""
        if block.feed == "wire":
            # The trap's riser splits: north to the reads, east to the arm.
            first = split - 1
            self.cells[4, first - 1] = "+"
            self.lay([(4, first), (4, split)], ")")
            self.sieve(split, ops, join)
        else:
            # Bit 0 comes along row 2 as -1; the program starts at 0.
            first = split + 1
            self.cells.setdefault((2, split - 1), " ")
            self.cells[2, split] = "+"
            drop = ")" if block.feed == "start" else "))"
            self.arm(split, ops, join, drop)
        self.reads(range(first, first + block.reads))
        self.cells[2, first + block.reads] = "-"


def _columns(drawn: list[_Block]) -> int:
    """Return the columns of a drawing, but the print's three."""
    return sum(_layout(block).width * k for block, k in Counter(drawn).items())


def _draw(drawn: list[_Block]) -> str:
    """Draw blocks from the west edge to the print."""
    canvas = _Canvas()
    end = 0
    for block in drawn:
        end = canvas.block(end, block)
    # The wire past the last join already takes 1 off the answer's label.
    canvas.lay([(canvas.wire, end + i) for i in range(3)], "---")
    # A cod looks only at its four neighbours, so a wave touching no water
    # walls nothing: it is drawn as sealed water, a space.  A corner is such
    # a wave but is drawn, as on the page, for 2 characters a program.
    # Trailing spaces are dropped; the interpreter pads rows with waves.
    grid = [[" "] * (end + 3) for _ in range(canvas.wire + 2)]
    for r, c in canvas.cells:
        for y in range(max(0, r - 1), min(len(grid), r + 2)):
            for x in range(max(0, c - 1), min(end + 3, c + 2)):
                grid[y][x] = "~"
    for (r, c), ch in canvas.cells.items():
        grid[r][c] = ch
    return "\n".join("".join(row).rstrip(" ") for row in grid)


def _cuts(n: int) -> range:
    """Return the heights to share at, two below the root's at most."""
    return range(1, n - 1)


def cod(truth_table: str) -> str:
    """Build a COD program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    tree = _Tree(truth_table, n)
    options = [tree.blocks(0)]
    if "0" in truth_table and "1" in truth_table:
        # A tree that sends its answers itself, and then one that shares them.
        options += [tree.blocks(cut, answers=True) for cut in _cuts(n)]
        options += [tree.renumbered(cut) for cut in _cuts(n)]
        if n > 2:
            options.append(tree.windowed())
    # Every drawing has the same rows, so the narrowest has the least area.
    return _draw(min(filter(None, options), key=_columns))


def cod_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return cod(request.table)
