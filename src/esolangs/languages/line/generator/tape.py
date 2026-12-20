"""Tape lookup: the inputs move the pointer, one drawn strand holds the table.

Cell 0 is set to 1.  Each address bit of weight ``w`` moves ``w`` cells left
if it is 1, in a loop that clears it.  The last input ``x`` stays in the cell
reached, which gains 4, and a loop returns to cell 0.  The table then runs
left, a cell for each two rows: 0 to 3, added to what is there.  Scanning
back right, a cell of 0 to 3 runs out within three decrements; the marked one
does not and holds ``x`` plus its entry, whose answer is ``_ANSWERS`` there.

The drawing is one path folded into vertical strands between two lines.  A
``<`` ends on a sideways leg and a ``+`` run on a diagonal, so table cells
need no straight between them: ``u(1+v)`` pixels down, ``u*v`` across.  Every
strand leans the same way and is placed as far left as its rows allow.

Size:
    about 1,900 pixels per row of a random table at unit 20, and 330,000.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from itertools import count, pairwise
from math import isqrt

from esolangs.generation.projection import InputProjection

from .layout import Node, _op_segments, _rotate, chain
from .render import Canvas, _arrowhead
from .shared import CanvasPlan

type Point = tuple[int, int]
type Stroke = list[Point]
type Token = tuple[str, int]

_DOWN, _UP, _WEST = (1, 0), (-1, 0), (0, -1)
#: Rows or columns from one stroke's ink to the next: two blank pixels.
_GAP = 3
#: The answer for the last input plus the entry: each pair of answers is two
#: neighbours here, so both values of the input read one entry.
_ANSWERS = "01100"
_ENTRIES = {_ANSWERS[v : v + 2]: v for v in range(4)}
#: Pairs that share a corner: the second kink's first leg bends off the first's
#: last.  Any other two need a straight between them.
_JOINED = {"<<", "<+", "+<", ">>"}


def _straight(unit: int) -> int:
    """The shortest leg the extractor's three-quarter-unit probe reads."""
    return 3 * unit // 4 + 1


def least_height(unit: int) -> int:
    """Rows between the two lines that the scan's staircase needs."""
    return 9 * _straight(unit) + 7 * unit + 2


def _rows(token: Token, unit: int) -> int:
    op, times = token
    return unit * {"i": 2, "o": 2}.get(op, times)


def _draw(tokens: Iterable[Token], at: Point, heading: Point, unit: int) -> Stroke:
    """Corners of ``tokens`` drawn from ``at``, a straight at either end."""
    y, x = at
    points = [at]

    def go(direction: Point, length: int) -> None:
        nonlocal y, x
        y, x = y + direction[0] * length, x + direction[1] * length
        points.append((y, x))

    before = ""
    for op, times in tokens:
        if before + op not in _JOINED:
            go(heading, _straight(unit))
        for direction, length in _op_segments(op, times)[1:-1]:
            go(_rotate(direction, heading), length * unit)
        before = op
    go(heading, _straight(unit))
    return points


def _cut(tokens: Iterable[Token], room: int, unit: int) -> list[list[Token]]:
    """Cut ``tokens`` into strands of at most ``room`` rows."""
    parts: list[list[Token]] = [[]]
    used, before = 2 * _straight(unit), ""
    for token in tokens:
        joined = before + token[0] in _JOINED or not parts[-1]
        rows = _rows(token, unit) + (0 if joined else _straight(unit))
        if parts[-1] and used + rows > room:
            parts.append([])
            used, rows = 2 * _straight(unit), _rows(token, unit)
        parts[-1].append(token)
        used += rows
        before = token[0]
    return parts


def _extents(strokes: Iterable[Stroke]) -> tuple[dict[int, int], dict[int, int]]:
    """The leftmost and rightmost column inked in each row."""
    left: dict[int, int] = {}
    right: dict[int, int] = {}
    for stroke in strokes:
        for ends in pairwise(stroke):
            (y, x), (end_y, end_x) = sorted(ends)
            lean = (end_x > x) - (end_x < x)
            for row in range(y, end_y + 1):
                low = high = x + lean * (row - y)
                if y == end_y:
                    high = end_x
                if low < left.get(row, low + 1):
                    left[row] = low
                if high > right.get(row, high - 1):
                    right[row] = high
    return left, right


class _Band:
    """Strokes placed left to right between row 0 and row ``height``."""

    def __init__(self, height: int, unit: int) -> None:
        self.height, self.unit = height, unit
        self.straight = _straight(unit)
        self.strokes: list[Stroke] = []
        # The arrowhead faces down from (0, 0).
        self.edge = [unit // 2 if row < unit else -height for row in range(height + 1)]
        #: The path's end, on one of the two lines.
        self.end: Point | None = None

    @property
    def column(self) -> int:
        """The column of the path's end."""
        assert self.end is not None
        return self.end[1]

    def ink(self, stroke: Stroke) -> None:
        """Draw ``stroke`` where it stands."""
        self.strokes.append(stroke)
        for row, column in _extents([stroke])[1].items():
            self.edge[row] = max(self.edge[row], column)

    def place(self, strokes: list[Stroke], after: int | None = None) -> int:
        """Shift ``strokes`` to the first clear columns, column 0 past ``after``."""
        left, right = _extents(strokes)
        edge = self.edge
        shift = max(
            max(edge[max(0, row - _GAP + 1) : row + _GAP]) + _GAP - column
            for row, column in left.items()
        )
        if after is not None:
            shift = max(shift, after + self.straight)
        for row, column in right.items():
            edge[row] = max(edge[row], column + shift)
        self.strokes += [[(y, x + shift) for y, x in stroke] for stroke in strokes]
        return shift

    def strand(self, tokens: Iterable[Token], top: int, low: int, *, down: bool) -> int:
        """Draw ``tokens`` from the path's end to the other line; its column."""
        start, stop, heading = (top, low, _DOWN) if down else (low, top, _UP)
        stroke = _draw(tokens, (start, 0), heading, self.unit)
        assert (stop - stroke[-1][0]) * heading[0] >= 0
        stroke.append((stop, stroke[-1][1]))
        if not self.strokes:
            shift = 0
            self.ink(stroke)
        elif self.end is None:
            shift = self.place([stroke])
        else:
            column = self.column
            shift = self.place([stroke], column)
            self.ink([(start, column), (start, shift)])
        self.end = stop, stroke[-1][1] + shift
        return shift

    def flow(self, tokens: Iterable[Token], *, down: bool, end_down: bool) -> None:
        """Fold ``tokens`` into whole strands; the last heads as ``end_down``."""
        parts = _cut(tokens, self.height, self.unit)
        if (down == end_down) != len(parts) % 2:
            parts.append([])
        for part in parts:
            self.strand(part, 0, self.height, down=down)
            down = not down

    def move(self, weight: int) -> None:
        """Loop ``-`` and ``weight`` moves while the cell is nonzero.

        The test is at the top of a rising stem.  Its left arm runs back over
        the body, which rejoins the stem near the foot; zero leaves right.
        """
        column, height = self.column, self.height
        low = height - self.straight - _GAP
        parts = _cut([("-", 1), *[("<", 1)] * weight], low - _GAP, self.unit)
        if not len(parts) % 2:
            parts.append([])
        self.end = None
        first = self.strand(parts[0], 0, low, down=True)
        for at, part in enumerate(parts[1:]):
            self.strand(part, _GAP, low, down=bool(at % 2))
        stem = self.place([[(height, 0), (0, 0)]], max(self.column, column))
        self.ink([(height, column), (height, stem)])
        self.ink([(low, self.column), (low, stem)])
        self.ink([(0, first), (0, stem)])
        self.end = 0, stem

    def mark(self, tokens: list[Token]) -> None:
        """Draw ``tokens``, the last ``>``, then ``>`` again while on a zero."""
        unit, straight, height = self.unit, self.straight, self.height
        join = height - 2 * straight - unit
        parts = _cut(tokens, join, unit)
        if len(parts) > 1:
            before = [token for part in parts[:-1] for token in part]
            self.flow(before, down=True, end_down=False)
        stem = _draw(parts[-1], (0, 0), _DOWN, unit)
        foot = height, stem[-1][1]
        stem.append(foot)
        side = foot[1] - unit - _GAP - straight
        body = _draw([(">", 1)], (height, side), _UP, unit)
        strokes = [stem, [foot, (height, side)], body, [body[-1], (join, foot[1])]]
        if self.end is None:
            shift = self.place(strokes)
        else:
            column = self.column
            shift = self.place(strokes, column)
            self.ink([(0, column), (0, shift)])
        self.end = height, foot[1] + shift

    def scan(self) -> None:
        """Draw the scan and the three tests that print: a rising staircase."""
        unit, straight, height = self.unit, self.straight, self.height
        rise = straight + unit
        step = rise + straight
        row, column = height - step - 2, step + 2 * straight
        strokes: list[Stroke] = [[(height, 0), (row, 0), (row, column)]]
        # A zero moves right and rejoins the approach.
        corner = row + step, column
        back = _draw([(">", 1)], corner, _WEST, unit)
        strokes += [[(row, column), corner], back, [back[-1], (row, back[-1][1])]]

        def climb(extra: int = 0) -> tuple[Point, Point]:
            """Decrement on the way up to the next test; both tests."""
            nonlocal row, column
            below = row, column
            turn = row - straight, column + straight
            row, column = row - rise, column + step + extra
            strokes.append(
                [
                    below,
                    (turn[0], below[1]),
                    turn,
                    (row, turn[1] + unit),
                    (row, column),
                ]
            )
            return below, (row, column)

        def join() -> None:
            """Decrement, then test; a zero shares the arm of the test below."""
            below, test = climb()
            meet = below[0] + straight
            strokes.append([test, (meet, test[1]), (meet, below[1])])

        for _ in range(3):
            join()
        _, test = climb()
        strokes.append(_draw([("o", 1)], test, _DOWN, unit))
        _, test = climb(unit + _GAP)
        landing = test[0] + straight, test[1]
        strokes += [
            [test, landing],
            _draw([("+", 1), ("o", 1)], landing, _DOWN, unit),
        ]
        join()
        # Neither one nor two left: the cell behind was scanned to zero.
        top, side = row - straight, column + unit + _GAP + straight
        strokes += [
            [(row, column), (top, column), (top, side)],
            _draw([("<", 1), ("o", 1)], (top, side), _DOWN, unit),
        ]
        column = self.column
        shift = self.place(strokes, column)
        self.ink([(height, column), (height, shift)])

    def plan(self) -> CanvasPlan:
        """Plan the canvas: the strokes inside a margin of one unit."""
        unit = self.unit
        rows = [y for stroke in self.strokes for y, _ in stroke]
        columns = [x for stroke in self.strokes for _, x in stroke]
        top, left = unit - min(rows), unit - min(columns)
        width, height = max(columns) + left + unit, max(rows) + top + unit

        def rasterize() -> Canvas:
            canvas = Canvas(width, height)
            for stroke in self.strokes:
                canvas.line([(x + left, y + top) for y, x in stroke])
            _arrowhead(canvas, top, left, _DOWN, unit)
            return canvas

        return CanvasPlan(rasterize, width, height)


def _reads(kept: tuple[int, ...]) -> Iterator[int]:
    """Reads up to each kept input, which overwrites the ignored before it."""
    for before, at in pairwise((-1, *kept)):
        yield at - before


def _table(core: str) -> list[Token]:
    """The table's cells, an entry of 0 as a bare move."""
    tokens = []
    for at in range(0, len(core), 2):
        tokens.append(("<", 1))
        if entry := _ENTRIES[core[at : at + 2]]:
            tokens.append(("+", entry))
    return tokens


def tape_plan(
    core: str, n: int, kept: tuple[int, ...], height: int, unit: int
) -> CanvasPlan:
    """Plan the lookup of ``core`` over at least two ``kept`` inputs of ``n``."""
    band = _Band(height, unit)
    tokens: list[Token] = [("+", 1), ("<", 1)]
    *address, last = _reads(kept)
    for level, reads in enumerate(address):
        tokens += [("i", 1)] * reads
        band.flow(tokens, down=True, end_down=True)
        band.move(1 << len(address) - 1 - level)
        tokens = []
    band.mark([*[("i", 1)] * last, ("+", 4), (">", 1)])
    # Cell 0 has done its work, so the trailing ignored inputs land there.
    trailing = [("i", 1)] * (n - 1 - kept[-1])
    band.flow([*trailing, *_table(core)], down=False, end_down=True)
    band.scan()
    return band.plan()


def tape_graph(core: str, n: int, kept: tuple[int, ...]) -> Node:
    """The drawn program's nodes."""

    def follow(ops: str, rest: Node) -> Node:
        head = node = chain(*ops)
        while node.next is not None:
            node = node.next
        node.next = rest
        return head

    one = chain("+", "o")
    test = Node("?", zero=one, nonzero=chain("<", "o"))
    test = Node("?", zero=one, nonzero=Node("-", next=test))
    test = Node("?", zero=Node("o"), nonzero=Node("-", next=test))
    back = Node(">")
    for _ in range(4):
        test = Node("?", zero=back, nonzero=Node("-", next=test))
    back.goto = test
    cells = "".join(op * times for op, times in _table(core))
    rest = follow("i" * (n - 1 - kept[-1]) + cells, test)
    home = Node("?", nonzero=rest)
    home.zero = Node(">", goto=home)
    *address, last = _reads(kept)
    rest = follow("i" * last + "++++>", home)
    for level, reads in enumerate(reversed(address)):
        loop = Node("?", zero=rest)
        loop.nonzero = body = chain("-", *"<" * (1 << level))
        while body.next is not None:
            body = body.next
        body.goto = loop
        rest = follow("i" * reads, loop)
    return follow("+<", rest)


def tape_plans(
    projection: InputProjection, unit: int, *, square: bool = False
) -> Iterator[CanvasPlan]:
    """Plan the lookup at a few heights; ``square`` goes on until one is taller.

    Heights past the least trade shorter turns for more lean: the three here
    come within 2% of the best of 18 on random tables at n=5..13.
    """
    n, kept, core = projection
    if len(kept) < 2:
        return
    least = least_height(unit)
    if not square:
        for extra in (0, 2, 4):
            yield tape_plan(core, n, kept, least + extra * unit, unit)
        return
    for half in count():
        plan = tape_plan(core, n, kept, isqrt(least * least << half), unit)
        yield plan
        if plan.height >= plan.width:
            return
