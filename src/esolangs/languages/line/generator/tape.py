"""Tape lookup: the inputs move the pointer, one drawn strand holds the table.

Cell 0 is set to 1.  Each input weighs ``w`` and moves ``w`` cells left if it is
1, or right if ``w`` is negative, in a loop that clears it.  A loop then returns
to cell 0, the table runs left from it, a cell a row and added to what is there,
and a scan back right finds the marked cell, the only one too large to run out:
two decrements leave the answer.

A place value an input is the plain lookup.  Weights whose sum decides the
table leave only the outputs by sum (n=12 majority 9,199,868 -> 221,674
pixels); a start that many cells left makes room for the negative ones.

The drawing is one path folded into vertical strands between two lines.  A
``<`` ends on a sideways leg and a ``+`` run on a diagonal, so table cells
need no straight between them: ``u(1+v)`` pixels down, ``u*v`` across.  Every
strand leans the same way and is placed as far left as its rows allow.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from functools import cache
from itertools import count, pairwise
from math import isqrt
from operator import sub

from esolangs.generation.projection import InputProjection, WeightedLookup

from .layout import Node, _op_segments, _rotate, chain, follow, last
from .render import _UNIT, CanvasPlan, stroke_plan

type Point = tuple[int, int]
type Stroke = list[Point]
type Token = tuple[str, int]

#: Past any column.
_FAR = 1 << 40
_DOWN, _UP, _WEST = (1, 0), (-1, 0), (0, -1)
#: Columns from one stroke's ink to the next: two blank pixels at the shipped
#: unit.  Below it a leg is near the probe's length, and needs ``_CLEAR``.
_GAP = 3
#: The same between two corners, and rows between two lines.  The extractor's
#: band is three pixels wide: a line three from a corner carries the corner's
#: own ink on and reads as one more branch.
_CLEAR = 4
_LEFT, _RIGHT = ("<", 1), (">", 1)
#: Pairs that share a corner: the second kink's first leg bends off the first's
#: last.  Any other two need a straight between them.
_JOINED = {"<<", "<+", "+<", ">>"}


def _gap(unit: int) -> int:
    """Columns from one stroke's ink to the next."""
    return _GAP if unit >= _UNIT else _CLEAR


def _straight(unit: int) -> int:
    """The shortest leg the extractor's three-quarter-unit probe reads."""
    return 3 * unit // 4 + 1


def least_height(unit: int) -> int:
    """Rows between the two lines that the scan needs."""
    straight = _straight(unit)
    return max(3 * straight + 3 * unit, 4 * straight + 2 * unit + 2)


def _rows(token: Token, unit: int) -> int:
    op, times = token
    return unit * {"i": 2, "o": 2}.get(op, times)


@cache
def _steps(token: Token, heading: Point, unit: int) -> tuple[Point, ...]:
    """The moves that draw ``token``, without the straights around it."""
    steps = []
    for direction, length in _op_segments(*token)[1:-1]:
        dy, dx = _rotate(direction, heading)
        steps.append((dy * length * unit, dx * length * unit))
    return tuple(steps)


def _draw(tokens: Iterable[Token], at: Point, heading: Point, unit: int) -> Stroke:
    """Corners of ``tokens`` drawn from ``at``, a straight at either end."""
    y, x = at
    points = [at]
    straight = heading[0] * _straight(unit), heading[1] * _straight(unit)
    before = ""
    for token in tokens:
        steps = _steps(token, heading, unit)
        if before + token[0] not in _JOINED:
            steps = (straight, *steps)
        for dy, dx in steps:
            y, x = y + dy, x + dx
            points.append((y, x))
        before = token[0]
    points.append((y + straight[0], x + straight[1]))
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


def _extents(strokes: list[Stroke]) -> tuple[int, list[int], list[int]]:
    """The top row, and the leftmost and rightmost column inked in each from it."""
    rows = [y for stroke in strokes for y, _ in stroke]
    top, size = min(rows), max(rows) - min(rows) + 1
    left, right = [_FAR] * size, [-_FAR] * size
    # The rows inked so far lie from ``high`` to ``low``.
    high, low = size, -1
    for stroke in strokes:
        for ends in pairwise(stroke):
            (y, x), (end_y, end_x) = sorted(ends)
            y, end = y - top, end_y - top
            if end == y:
                left[y], right[y] = min(left[y], x), max(right[y], end_x)
            else:
                lean = (end_x > x) - (end_x < x)
                count = end + 1 - y
                run = [*range(x, x + lean * count, lean)] if lean else [x] * count
                if y >= low or end <= high:
                    # Only the joint can be inked: the rest needs no comparing.
                    joint, column = (y, x) if y >= low else (end, end_x)
                    ends_at = min(left[joint], column), max(right[joint], column)
                    left[y : end + 1] = right[y : end + 1] = run
                    left[joint], right[joint] = ends_at
                else:
                    left[y : end + 1] = map(min, left[y : end + 1], run)
                    right[y : end + 1] = map(max, right[y : end + 1], run)
            high, low = min(high, y), max(low, end)
    return top, left, right


class TooWideError(Exception):
    """The drawing is wider than it is tall, and than ``limit``."""


class Band:
    """Strokes placed left to right between row 0 and row ``height``."""

    def __init__(self, height: int, unit: int, limit: int | None = None) -> None:
        """Start at the arrowhead, which faces down from (0, 0)."""
        self.height, self.unit = height, unit
        #: The column past which the drawing is given up, if any.
        self.limit = None if limit is None else max(limit, height + 4 * unit)
        self.straight = _straight(unit)
        self.strokes: list[Stroke] = []
        # The rows a gap reaches past each line stay clear.
        beyond = [-_FAR] * (_gap(unit) - 1)
        inked = (unit // 2 if row < unit else -height for row in range(height + 1))
        self.edge = [*beyond, *inked, *beyond]
        #: The rightmost corner in each row.
        self.corners = [-height] * (height + 1)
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
        top, _, right = _extents([stroke])
        self._cover(top, right, 0)
        self._corner(stroke, 0)

    def _cover(
        self, top: int, right: list[int], shift: int, *, clear: bool = False
    ) -> None:
        """Move the edge out to ``right``, past it in every row if ``clear``."""
        start = top + _gap(self.unit) - 1
        rows = slice(start, start + len(right))
        ink = [x + shift for x in right]
        self.edge[rows] = ink if clear else map(max, self.edge[rows], ink)

    def _corner(self, stroke: Stroke, shift: int) -> None:
        for y, x in stroke:
            self.corners[y] = max(self.corners[y], x + shift)

    def place(self, strokes: list[Stroke], after: int | None = None) -> int:
        """Shift ``strokes`` to the first clear columns, column 0 past ``after``."""
        top, left, right = _extents(strokes)
        gap = _gap(self.unit)
        # A row's gap reaches the rows less than it away: each offset a slice.
        near = [self.edge[top + at : top + at + len(left)] for at in range(2 * gap - 1)]
        shift: int = gap + max(map(sub, map(max, *near), left))
        corners = self.corners
        shift = max(
            shift,
            *(
                max(corners[max(0, y - 2) : y + 3]) + _CLEAR - x
                for stroke in strokes
                for y, x in stroke
            ),
        )
        if after is not None:
            shift = max(shift, after + self.straight)
        if self.limit is not None and shift > self.limit:
            raise TooWideError
        self._cover(top, right, shift, clear=len(strokes) == 1)
        for stroke in strokes:
            self._corner(stroke, shift)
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
        """Loop ``-`` and ``weight`` moves left while the cell is nonzero.

        The test is at the top of a rising stem.  Its left arm runs back over
        the body, which rejoins the stem near the foot; zero leaves right.
        """
        step = _LEFT if weight > 0 else _RIGHT
        foot, column = self.height, self.column
        low = foot - self.straight - _CLEAR
        self.end = None
        first = self._fold([("-", 1), *[step] * abs(weight)], _CLEAR, low)
        stem = self.place([[(foot, 0), (0, 0)]], max(self.column, column))
        self.ink([(foot, column), (foot, stem)])
        self.ink([(low, self.column), (low, stem)])
        self.ink([(0, first), (0, stem)])
        self.end = 0, stem

    def _fold(self, tokens: list[Token], high: int, low: int) -> int:
        """Fold ``tokens`` down to ``low``, the first from the top line; its column."""
        parts = _cut(tokens, low - high, self.unit)
        if not len(parts) % 2:
            parts.append([])
        first = self.strand(parts[0], 0, low, down=True)
        for at, part in enumerate(parts[1:]):
            self.strand(part, high, low, down=bool(at % 2))
        return first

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
        column = self.column
        shift = self.place(strokes, column)
        self.ink([(0, column), (0, shift)])
        self.end = height, foot[1] + shift

    def scan(self) -> None:
        """Draw the scan and what prints: a rising staircase of two tests."""
        unit, straight, height = self.unit, self.straight, self.height
        rise = straight + unit
        step = rise + straight
        row, column = height - step - 2, step + 2 * straight
        # A zero moves right and rejoins the approach.
        corner = row + step, column
        back = _draw([_RIGHT], corner, _WEST, unit)
        # Decrement on the way up to the next test, whose zero shares this arm.
        turn = row - straight, column + straight
        test = row - rise, column + step
        strokes: list[Stroke] = [
            [(height, 0), (row, 0), (row, column)],
            [(row, column), corner],
            back,
            [back[-1], (row, back[-1][1])],
            [(row, column), (turn[0], column), turn, (test[0], turn[1] + unit), test],
            [test, (row + straight, test[1]), (row + straight, column)],
        ]
        tokens = [("-", 1), ("o", 1)]
        rows = sum(_rows(token, unit) + straight for token in tokens) + straight
        top, side = min(test[0] - straight, height - rows), test[1] + unit
        side += _GAP + straight
        strokes.append([test, (top, test[1]), (top, side)])
        strokes.append(_draw(tokens, (top, side), _DOWN, unit))
        column = self.column
        shift = self.place(strokes, column)
        self.ink([(height, column), (height, shift)])

    def plan(self) -> CanvasPlan:
        """Plan the canvas of the strokes."""
        rows = [y for stroke in self.strokes for y, _ in stroke]
        columns = [x for stroke in self.strokes for _, x in stroke]
        box = min(rows), max(rows), min(columns), max(columns)
        return stroke_plan(box, lambda: self.strokes, self.unit)


def reads(kept: tuple[int, ...]) -> Iterator[int]:
    """Reads up to each kept input, which overwrites the ignored before it."""
    for before, at in pairwise((-1, *kept)):
        yield at - before


def _table(lookup: WeightedLookup) -> list[Token]:
    """The table's cells, a 0 as a bare move."""
    ones = [_LEFT, ("+", 1)]
    return [token for cell in lookup.table for token in ones[: 1 + int(cell)]]


def _start(lookup: WeightedLookup) -> str:
    """Set cell 0, then move left of it and of all the negative weights take off."""
    return "+<" + "<" * -sum(weight for weight in lookup.weights if weight < 0)


def tape_plan(
    lookup: WeightedLookup,
    projection: InputProjection,
    height: int,
    unit: int,
    limit: int | None = None,
) -> CanvasPlan:
    """Plan ``lookup`` over at least two kept inputs, ``height`` rows between its lines.

    One wider than it is tall and than ``limit`` is given up part drawn.
    """
    band = Band(height, unit, limit)
    tokens = [(op, 1) for op in _start(lookup)]
    for times, weight in zip(reads(projection.kept), lookup.weights, strict=True):
        band.flow([*tokens, *[("i", 1)] * times], down=True, end_down=True)
        band.move(weight)
        tokens = []
    band.mark([("+", 2), _RIGHT])
    # Cell 0 has done its work, so the trailing ignored inputs land there.
    trailing = [("i", 1)] * (projection.arity - 1 - projection.kept[-1])
    band.flow([*trailing, *_table(lookup)], down=False, end_down=True)
    band.scan()
    return band.plan()


def tall(lookup: WeightedLookup, unit: int) -> int:
    """The height for the least pixels, near enough.

    The best is near ``sqrt(cells) / 5`` units over the least: 3 at 255 cells,
    5 to 8 at 1,000 and 12 at 3,000.  More would not keep the area linear: strands
    of ones and of zeros in turn do not nest, and take 3,571 pixels a row at 15
    inputs, 2,409 with the bound (docs/proofs/line-sharing.md).
    """
    return least_height(unit) + min(12, isqrt(len(lookup.table)) // 5) * unit


def squarer(
    lookup: WeightedLookup, projection: InputProjection, unit: int, square: int
) -> Iterator[CanvasPlan]:
    """Plan at growing heights until one is taller than wide, or than ``square``."""
    least = least_height(unit)
    for half in count():
        height = isqrt(least * least << half)
        if height > square:
            return
        try:
            plan = tape_plan(lookup, projection, height, unit, square)
        except TooWideError:
            continue
        square = min(square, max(plan.width, plan.height))
        yield plan
        if plan.height >= plan.width:
            return


def _loop(rest: Node, ops: str) -> Node:
    """Run ``ops`` while nonzero."""
    body = chain(*ops)
    last(body).goto = test = Node("?", zero=rest, nonzero=body)
    return test


def tape_graph(lookup: WeightedLookup, projection: InputProjection) -> Node:
    """The drawn program's nodes."""
    n, kept, _ = projection
    back = Node(">")
    back.goto = scan = Node("?", zero=back)
    scan.nonzero = Node("-", next=Node("?", zero=back, nonzero=chain("-", "o")))
    cells = "".join(op * times for op, times in _table(lookup))
    # Move right to the first cell that is not zero.
    home = Node("?", nonzero=follow("i" * (n - 1 - kept[-1]) + cells, scan))
    home.zero = Node(">", goto=home)
    rest = follow("++>", home)
    for times, weight in reversed([*zip(reads(kept), lookup.weights, strict=True)]):
        rest = follow("i" * times, _loop(rest, "-" + "<" * weight + ">" * -weight))
    return follow(_start(lookup), rest)
