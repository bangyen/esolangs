"""Tape lookup: the inputs move the pointer, one drawn strand holds the table.

Cell 0 is set to 1.  Each input weighs ``w`` and moves ``w`` cells left if it is
1, or right if ``w`` is negative, in a loop that clears it.  A loop then returns
to cell 0, the table runs left from it, a cell a row and added to what is there,
and a scan back right finds the marked cell, the only one too large to run out:
two decrements leave the answer.

From six inputs a cell can hold two rows (:func:`paired`), as 0 to 3.  The last
input ``x`` stays in the cell reached, which gains 4, so three decrements leave
``x`` plus the entry, whose answer is ``_ANSWERS`` there.

Any lookup may instead count a run of its address inputs by doubling
(:func:`doubling`): each weight in the run a multiple of the next, the count reads
the first and takes ``r`` times itself onto each later one, so an input costs a
loop of five commands whatever its weight, and the count, at most 31, hops the
run's last weight a pass: at n=12 with two rows a cell, three runs of 64 moves
drawn instead of 1,984 moves.  It is raced beside the moves
([ablations.doubled_address]).

A lookup by place value may instead write the table's zero runs (:func:`gaps`), a
cell the zeros before each one: a unit a row.  The inputs are read after it into one
count, the row plus one, which a walk takes down a unit a row and carries a cell
right past each one, so its steps grow as the square of the rows
([ablations.gap_table]).

A place value an input is the plain lookup.  Weights whose sum decides the
table leave only the outputs by sum (n=12 majority 9,199,868 -> 175,272
pixels); a start that many cells left makes room for the negative ones.

The drawing is one path folded into vertical strands between two lines.  A
``<`` ends on a sideways leg and a ``+`` run on a diagonal, so table cells
need no straight between them: ``u(1+v)`` pixels down, ``u*v`` across.  Every
strand leans the same way and is placed as far left as its rows allow.  Where the
table's strands are cut decides how close they stand (:func:`_packed`; n=12 random:
5,384,158 -> 4,502,132 pixels, 2026-12-26).
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Iterator
from functools import cache
from itertools import accumulate, count, groupby, pairwise, product
from math import inf, isqrt
from operator import itemgetter, sub
from typing import NamedTuple

from esolangs.generation.projection import InputProjection, WeightedLookup

from .layout import Node, _op_segments, _rotate, chain, follow, last
from .render import _UNIT, CanvasPlan, stroke_plan

type Point = tuple[int, int]
type Stroke = list[Point]
type Token = tuple[str, int]
#: The strands cut so far, last first: the ones before, its kinks, its late start.
type _Cuts = tuple[_Cuts, str, int] | None
#: The column a way ends in, how far its last strand is moved and that one's edge.
type _Way = tuple[int, int, list[int], _Cuts]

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
_RIGHT = (">", 1)
#: The answer for the last input plus the entry: each pair of answers is two
#: neighbours here, so both values of the input read one entry.
_ANSWERS = "01100"
#: What prints 0, 1 or 2, and more left: the cell behind was scanned to zero.
_PRINTS = "o", "+o", "<o"
#: Kinks a table strand may be short of full, and fifths of a unit it may start late.
_SHORT, _LATE = 2, 2
#: Pairs that share a corner: the second kink's first leg bends off the first's
#: last.  Any other two need a straight between them.
_JOINED = {"<<", "<+", "+<", ">>"}


class Tape(NamedTuple):
    """A strand of cells, and the cells each input moves left where it is 1."""

    weights: tuple[int, ...]
    cells: tuple[int, ...]
    #: Two rows a cell, the last input picking between them.
    paired: bool = False
    #: A run of the address inputs is counted by doubling (:func:`_doubled`).
    doubled: bool = False
    #: The cells are the table's zero runs, walked by the whole count (:func:`gaps`).
    gaps: bool = False


def one_row(lookup: WeightedLookup) -> Tape:
    """Write a row or a sum of ``lookup`` a cell."""
    return Tape(lookup.weights, tuple(map(int, lookup.table)))


def paired(lookup: WeightedLookup) -> Tape | None:
    """Write two rows of a lookup by place value a cell; None for a small table."""
    weights, table = lookup
    if len(weights) < 6:
        return None
    rows = (table[at : at + 2] for at in range(0, len(table), 2))
    return Tape(
        tuple(weight // 2 for weight in weights[:-1]),
        tuple(map(_ANSWERS.index, rows)),
        paired=True,
    )


def doubling(lookup: Tape) -> Tape | None:
    """The same lookup with a run of its address counted by doubling, if one pays."""
    if lookup.doubled or _doubled(lookup.weights) is None:
        return None
    return lookup._replace(doubled=True)


#: Most steps the walk of :func:`gaps` may take on a row: about two seconds.
_STEPS = 4_000_000


def _walked(table: str) -> int:
    """Steps the walk of :func:`gaps` takes on the last row, the longest.

    A zero costs seven; a one six, and six more for each unit of the count it carries.
    """
    steps, left = 0, len(table)
    for bit in table:
        left -= 1
        steps += 7 if bit == "0" else 6 + 6 * left
    return steps


def gaps(lookup: WeightedLookup) -> Tape | None:
    """The table as the zeros before each one and after the last, a cell each.

    The inputs are read into one count, the row plus one, past the far end; a walk
    takes it down a unit a zero or a one and carries it a cell right past each one,
    so the cells cost a unit a row (n=8 random: 257 units, not 396).  None where the
    walk would take more than ``_STEPS`` steps: they grow as the square of the rows.
    """
    weights, table = lookup
    if _walked(table) > _STEPS:
        return None
    runs = [len(run) for run in table.split("1")]
    if not runs[-1]:
        runs.pop()
    return Tape(weights, tuple(runs), gaps=True)


def _gap(unit: int) -> int:
    """Columns from one stroke's ink to the next."""
    return _GAP if unit >= _UNIT else _CLEAR


def _straight(unit: int) -> int:
    """The shortest leg the extractor's three-quarter-unit probe reads."""
    return 3 * unit // 4 + 1


def least_height(
    unit: int, *, paired: bool = False, doubled: bool = False, gaps: bool = False
) -> int:
    """Rows between the two lines that the scan needs, and a doubled count's hop.

    The hop's carry is a loop in a loop, each a line and a corner in from the last.
    The walk of :func:`gaps` holds ``>`` and the leaf ``+o`` over the path under it.
    """
    straight = _straight(unit)
    if gaps:
        return 6 * straight + 4 * unit - _CLEAR + 1
    if paired:
        return 9 * straight + 7 * unit + 2
    least = max(3 * straight + 3 * unit, 4 * straight + 2 * unit + 2)
    return max(least, 4 * straight + unit + 4 * _CLEAR) if doubled else least


def _tokens(text: str) -> Iterator[Token]:
    """The kinks of ``text``: one a run of ``+``, one any other command."""
    for op, run in groupby(text):
        times = len(list(run))
        yield from [(op, times)] if op == "+" else [(op, 1)] * times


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
    """Cut ``tokens`` into strands of at most ``room`` rows, a run where one is full."""
    parts: list[list[Token]] = [[]]
    used, before = 2 * _straight(unit), ""
    for op, times in tokens:
        left = times
        while left:
            joined = before + op in _JOINED or not parts[-1]
            start = used + (0 if joined else _straight(unit))
            fit = min(left, (room - start) // unit) if op == "+" else left
            if parts[-1] and (fit < 1 or start + _rows((op, fit), unit) > room):
                parts.append([])
                used, before = 2 * _straight(unit), ""
                continue
            fit = max(fit, 1)
            parts[-1].append((op, fit))
            used, before = start + _rows((op, fit), unit), op
            left -= fit
    return parts


def _packed(
    cells: str, height: int, unit: int, *, down: bool, limit: float
) -> list[tuple[str, int]]:
    """Cut ``cells`` into strands that stand close, the first heading ``down``.

    A strand is full or up to ``_SHORT`` kinks short, and starts at once or
    ``_LATE`` fifths of a unit later: its lean and the rows of its sideways legs
    choose how near the next one stands.  That is all the next one depends on, so a
    shortest path over the last strands, at most six to a cut, is the narrowest way
    and the work is linear.  The last heads down.
    Past ``limit`` columns it gives up.
    """
    straight, size, gap = _straight(unit), len(cells), _gap(unit)
    leads = straight, straight + _LATE * unit // 5
    # Two strands come nearest where a kink of either ends: these rows, the same
    # when turned half round, with as many in each unit.
    ends = {row % unit for lead in leads for row in (lead, height - lead)}
    rows = [y for y in range(straight, height - straight + 1) if y % unit in ends]
    # The columns of the path if it were one strand, from one kink to the next.
    base = [0, *accumulate(-unit * (op == "+") for op in cells)]
    edges = []
    for lead in leads:
        offsets = [y - lead for y in rows if lead < y <= lead + unit]
        right = [
            at + (y if op == "<" else -y)
            for at, op in zip(base, cells, strict=False)
            for y in offsets
        ]
        # A ``<`` comes back along its last row.
        left = [
            at - unit * (y == unit) if op == "<" else at
            for at, (op, y) in zip(right, product(cells, offsets), strict=True)
        ]
        # Turned half round, a strand's edges are these read the other way.
        back = [-x for x in reversed(right)], [-x for x in reversed(left)]
        edges.append((lead, bisect_right(rows, lead), len(offsets), left, right, back))
    ways: dict[tuple[int, bool], list[_Way]] = {}
    ways[0, down] = [(0, -straight, [-_FAR] * len(rows), None)]
    for start, heads in product(range(size), (True, False)):
        found = ways.pop((start, heads), None)
        if not found:
            continue
        if min(column for column, *_ in found) > limit:
            raise TooWideError
        full = min(size - start, (height - 2 * straight) // unit)
        for lead, above, each, left, right, back in edges:
            lengths = [
                length
                for length in range(max(1, full - _SHORT), full + 1)
                if lead + length * unit + straight <= height
            ]
            if not lengths:
                continue
            if heads:
                near = _reach_down(found, above, each, left, base, start, lengths)
            else:
                near = _reach_up(found, above, each, back[0], base, start, lengths)
            for length, reach in zip(lengths, near, strict=True):
                stop = start + length
                first, end = base[start], base[stop]
                below = len(rows) - above - length * each
                if heads:
                    inked = right[start * each : stop * each]
                    edge = [first] * above + inked + [end] * below
                else:
                    inked = back[1][len(left) - stop * each : len(left) - start * each]
                    first, end = -first, -end
                    edge = [end] * below + inked + [first] * above
                shift, cuts = min(
                    (
                        (max(column + straight - first, moved + gap + most), cuts)
                        for (column, moved, _, cuts), most in zip(
                            found, reach, strict=True
                        )
                    ),
                    key=itemgetter(0),
                )
                cut = cuts, cells[start:stop], lead - straight
                ways.setdefault((stop, not heads), []).append(
                    (shift + end, shift, edge, cut)
                )
    last = ways.get((size, False)) or ways[size, True]
    rest = min(last, key=itemgetter(0))[-1]
    strands = [] if (size, False) in ways else [("", 0)]
    while rest is not None:
        rest, ops, late = rest
        strands.append((ops, late))
    return strands[::-1]


def _reach_down(
    found: list[_Way],
    above: int,
    each: int,
    left: list[int],
    base: list[int],
    start: int,
    lengths: list[int],
) -> list[list[int]]:
    """How far each way's edge reaches past the left of a strand heading down.

    One list a length in ``lengths``, one entry a way of ``found``: the most of
    the edge less the strand's left side, row by row.  The lengths share their
    first rows, so those are compared once and a longer one adds its last kinks.
    """
    reach: list[list[int]] = [[] for _ in lengths]
    at = start * each
    for _, _, edge, _ in found:
        done = lengths[0] * each
        most = max(map(sub, edge[above : above + done], left[at : at + done]))
        if above:
            most = max(most, max(edge[:above]) - base[start])
        for length, out in zip(lengths, reach, strict=True):
            rows = length * each
            if rows > done:
                inked = edge[above + done : above + rows], left[at + done : at + rows]
                most, done = max(most, *map(sub, *inked)), rows
            tail = edge[above + rows :]
            out.append(max(most, max(tail) - base[start + length]) if tail else most)
    return reach


def _reach_up(
    found: list[_Way],
    above: int,
    each: int,
    back: list[int],
    base: list[int],
    start: int,
    lengths: list[int],
) -> list[list[int]]:
    """:func:`_reach_down` for a strand heading up, ``back`` its right side turned.

    Turned half round its rows run the other way, so the lengths share their
    last rows, and a longer one adds kinks at the top.
    """
    reach: list[list[int]] = [[] for _ in lengths]
    at = len(back) - start * each
    for _, _, edge, _ in found:
        foot, done = len(edge) - above, lengths[0] * each
        most = max(map(sub, edge[foot - done : foot], back[at - done : at]))
        if above:
            most = max(most, max(edge[foot:]) + base[start])
        for length, out in zip(lengths, reach, strict=True):
            rows = length * each
            if rows > done:
                inked = edge[foot - rows : foot - done], back[at - rows : at - done]
                most, done = max(most, *map(sub, *inked)), rows
            head = edge[: foot - rows]
            out.append(max(most, max(head) + base[start + length]) if head else most)
    return reach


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

    def reach(self, strokes: list[Stroke], row: int) -> int:
        """Place ``strokes`` right of the path and run on to them along ``row``."""
        column = self.column
        shift = self.place(strokes, column)
        self.ink([(row, column), (row, shift)])
        return shift

    def strand(
        self,
        tokens: Iterable[Token],
        top: int,
        low: int,
        *,
        down: bool,
        late: int = 0,
    ) -> int:
        """Draw ``tokens`` from the path's end to the other line; its column."""
        start, stop, heading = (top, low, _DOWN) if down else (low, top, _UP)
        stroke = _draw(tokens, (start + late * heading[0], 0), heading, self.unit)
        stroke[0] = start, 0
        assert (stop - stroke[-1][0]) * heading[0] >= 0
        stroke.append((stop, stroke[-1][1]))
        if not self.strokes:
            shift = 0
            self.ink(stroke)
        elif self.end is None:
            shift = self.place([stroke])
        else:
            shift = self.reach([stroke], start)
        self.end = stop, stroke[-1][1] + shift
        return shift

    def flow(self, text: str, *, down: bool, end_down: bool) -> None:
        """Fold ``text`` into whole strands; the last heads as ``end_down``."""
        parts = _cut(_tokens(text), self.height, self.unit)
        if (down == end_down) != len(parts) % 2:
            parts.append([])
        for part in parts:
            self.strand(part, 0, self.height, down=down)
            down = not down

    def table(self, cells: str, *, down: bool) -> None:
        """Draw ``cells``, only ``<`` and ``+``, in strands that stand close."""
        # The walk of zero runs draws the table first.
        start = 0 if self.end is None else self.end[1]
        limit = inf if self.limit is None else self.limit - start
        strands = _packed(cells, self.height, self.unit, down=down, limit=limit)
        for ops, late in strands:
            self.strand(_tokens(ops), 0, self.height, down=down, late=late)
            down = not down

    def loop(self, body: str, carry: int, top: int = 0, foot: int = 0) -> None:
        """Loop ``body``, then move the cell ``carry`` left, while it is nonzero.

        The test is at the top of a rising stem.  Its left arm runs back over
        the body, which rejoins the stem near the foot; zero leaves right.
        """
        foot, column = foot or self.height, self.column
        low, high = foot - self.straight - _CLEAR, top + _CLEAR
        self.end = None
        first = self._fold(body, top, high, low)
        if carry:
            there, back = "<" * carry, ">" * carry
            self.loop(f"-{there}+{back}", 0, high, low)
            self._fold(there, high, high, low)
        stem = self.place([[(foot, 0), (top, 0)]], max(self.column, column))
        self.ink([(foot, column), (foot, stem)])
        self.ink([(low, self.column), (low, stem)])
        self.ink([(top, first), (top, stem)])
        self.end = top, stem

    def _fold(self, text: str, top: int, high: int, low: int) -> int:
        """Fold ``text`` down to ``low``, the first from ``top``; its column."""
        parts = _cut(_tokens(text), low - high, self.unit)
        if not len(parts) % 2:
            parts.append([])
        first = self.strand(parts[0], top, low, down=True)
        for at, part in enumerate(parts[1:]):
            self.strand(part, high, low, down=bool(at % 2))
        return first

    def mark(self, text: str) -> None:
        """Draw ``text``, the last ``>``, then ``>`` again while on a zero."""
        unit, straight, height = self.unit, self.straight, self.height
        join = height - 2 * straight - unit
        parts = _cut(_tokens(text), join, unit)
        if len(parts) > 1:
            before = sum(times for part in parts[:-1] for _, times in part)
            self.flow(text[:before], down=True, end_down=False)
        stem = _draw(parts[-1], (0, 0), _DOWN, unit)
        foot = height, stem[-1][1]
        stem.append(foot)
        side = foot[1] - unit - _GAP - straight
        body = _draw([(">", 1)], (height, side), _UP, unit)
        strokes = [stem, [foot, (height, side)], body, [body[-1], (join, foot[1])]]
        self.end = height, foot[1] + self.reach(strokes, 0)

    def scan(self, *, paired: bool) -> None:
        """Draw the scan and what prints: a rising staircase of tests."""
        unit, straight, height = self.unit, self.straight, self.height
        rise = straight + unit
        step = rise + straight
        row, column = height - step - 2, step + 2 * straight
        # A zero moves right and rejoins the approach.
        corner = row + step, column
        back = _draw([_RIGHT], corner, _WEST, unit)
        strokes: list[Stroke] = [
            [(height, 0), (row, 0), (row, column)],
            [(row, column), corner],
            back,
            [back[-1], (row, back[-1][1])],
        ]

        def climb(extra: int = 0) -> tuple[Point, Point]:
            """Decrement on the way up to the next test; both tests."""
            nonlocal row, column
            below = row, column
            turn = row - straight, column + straight
            row, column = row - rise, column + step + extra
            bend = row, turn[1] + unit
            strokes.append([below, (turn[0], below[1]), turn, bend, (row, column)])
            return below, (row, column)

        def join() -> None:
            """Decrement, then test; a zero shares the arm of the test below."""
            below, test = climb()
            meet = below[0] + straight
            strokes.append([test, (meet, test[1]), (meet, below[1])])

        def finish(text: str, top: int) -> None:
            """Draw what nonzero does after the last test, over ``top`` and down."""
            side = column + unit + _GAP + straight
            strokes.append([(row, column), (top, column), (top, side)])
            strokes.append(_draw(_tokens(text), (top, side), _DOWN, unit))

        join()
        if paired:
            join()
            join()
            # 0, then 1 or 2, then 3 or 4 is left.
            zero, one, more = _PRINTS
            _, test = climb()
            strokes.append(_draw(_tokens(zero), test, _DOWN, unit))
            _, test = climb(unit + _GAP)
            landing = test[0] + straight, test[1]
            strokes.append([test, landing])
            strokes.append(_draw(_tokens(one), landing, _DOWN, unit))
            join()
            finish(more, row - straight)
        else:
            rows = sum(_rows(t, unit) + straight for t in _tokens("-o")) + straight
            finish("-o", min(row - straight, height - rows))
        self.reach(strokes, height)

    def walk(self) -> None:
        """Draw the walk of :func:`gaps` from the path's end on the lower line.

        A rising stem moves right and tests the run.  Nonzero turns left, where
        ``-<-`` takes a unit off the run and the count: a zero count prints 0 from a
        leaf rising beside it, else it rejoins the stem.  Zero turns right: ``<-``,
        the count carried a cell right and ``>``; a zero count prints 1, else a path
        under the lower line rejoins the stem from the right.
        """
        unit, straight, height = self.unit, self.straight, self.height
        arm = unit + _CLEAR
        column = self.column
        # Left: the run's unit off, then the test of the count.
        body = _draw(_tokens("-<-"), (0, 0), _DOWN, unit)
        fork = body[-1]
        top, lefts, _ = _extents([body])
        # The leaf rises a unit either side of its column, clear of the body.
        reach = min(lefts[fork[0] - 2 * straight - 2 * unit - top :])
        leaf_x = min(fork[1] - arm, reach - _gap(unit) - unit)
        leaf = [fork, *_draw(_tokens("o"), (fork[0], leaf_x), _UP, unit)]
        self.end = None
        first = self.place([body, leaf])
        fork = fork[0], fork[1] + first
        # The stem: up from the lower line, ``>`` just under the test.
        kink = _draw([_RIGHT], (2 * straight + unit, 0), _UP, unit)
        stem = self.place([[(height, 0), *kink]], max(fork[1], column))
        self.ink([(height, column), (height, stem)])
        self.ink([fork, (fork[0], stem)])
        self.ink([(0, first), (0, stem)])
        # Right: a pocket the rejoining path rises in, then ``<-``.
        rise = stem + straight + unit
        self.ink([(0, stem), (0, rise + _CLEAR)])
        self.end = 0, rise + _CLEAR - straight
        self.flow("<-", down=True, end_down=True)
        self.loop("->+<", 0)
        test = _draw([_RIGHT], (0, 0), _DOWN, unit)
        low, at = test[-1]
        answer = [(low, at), *_draw(_tokens("+o"), (low, at - arm), _DOWN, unit)]
        shift = self.reach([test, answer], 0)
        at += shift
        under = height + _CLEAR
        back = height - 2 * straight
        assert answer[-1][0] + straight < under
        assert abs(back - fork[0]) > _CLEAR
        # Under the lower line, past the rows the band keeps.
        self.strokes.append(
            [
                (low, at),
                (low, at + arm),
                (under, at + arm),
                (under, rise),
                (back, rise),
                (back, stem),
            ]
        )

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


#: The most a doubled count holds: its hop carries it a cell a step, its square in all.
_DOUBLED = 31


def _doubled(weights: tuple[int, ...]) -> tuple[int, int, int] | None:
    """The run of inputs counted by doubling: its first, its length and its stride.

    In a run each weight is a multiple of the next, the last ``stride``; the count
    is their sum over the stride, at most ``_DOUBLED``.  A run's price is three
    moves a stride for the hop and a move a unit of every weight outside it; the
    least is taken where it saves 20 moves.  None where no run does.
    """
    moves = sum(map(abs, weights))
    best = None
    for first in range(len(weights)):
        for stop in range(first + 2, len(weights) + 1):
            run = weights[first:stop]
            if min(run) <= 0 or any(a % b or a < 2 * b for a, b in pairwise(run)):
                break
            stride = run[-1]
            if sum(weight // stride for weight in run) > _DOUBLED:
                break
            price = 3 * stride + moves - sum(run)
            if price <= moves - 20 and (best is None or price < best[0]):
                best = price, first, stop - first, stride
    return best and best[1:]


def _loops(lookup: Tape, kept: tuple[int, ...]) -> Iterator[tuple[str, str, int]]:
    """What runs before each loop on an address input, its body and its carry.

    An input moves the pointer its weight.  In a doubled run the first is read
    into the cell the pointer is on, the count; each later one into the cell left
    of it, onto which a loop moves the count times the ratio of their weights, so
    the count moves a cell left an input.  The count then hops a stride left a pass.
    """
    weights = lookup.weights
    first, length, stride = (lookup.doubled and _doubled(weights)) or (-1, 0, 0)
    # Cell 0 is set, and what the negative weights take off is left of it.
    before = "+<" + "<" * -sum(weight for weight in weights if weight < 0)
    for at, (times, weight) in enumerate(zip(reads(kept), weights, strict=False)):
        read = "i" * times
        if at == first:
            before += read
            continue
        if first < at < first + length:
            # Left of the count, which is a cell left of the pointer after the first.
            before += "<" * (1 + (at > first + 1)) + read + ">"
            yield before, "-<" + "+" * (weights[at - 1] // weight) + ">", 0
        else:
            yield before + read, "-" + "<" * weight + ">" * -weight, 0
        before = ""
        if at + 1 == first + length:
            yield "<", "-", stride


def _after(lookup: Tape, projection: InputProjection) -> tuple[str, str, str]:
    """What marks the cell reached, reads into cell 0 and writes the table from it."""
    n, kept, _ = projection
    last = list(reads(kept))[-1] if lookup.paired else 0
    mark = "i" * last + "+" * (4 if lookup.paired else 2) + ">"
    # Cell 0 has done its work, so the trailing ignored inputs land there.
    cells = "".join("<" + "+" * cell for cell in lookup.cells)
    if lookup.doubled:
        # A doubled count ends a cell left for each of its inputs after the first.
        cells = "<" * (_doubled(lookup.weights)[1] - 1) + cells  # type: ignore[index]
    return mark, "i" * (n - 1 - kept[-1]), cells


def _gap_reads(projection: InputProjection) -> Iterator[str]:
    """What runs before each doubling loop of :func:`gaps`, then before the walk.

    The table ends a cell right of the count.  The first input is read that many
    cells further left; each later one into the cell right of the count, which a
    loop moves there doubled, the last plus one.
    """
    n, kept, _ = projection
    times = list(reads(kept))
    before = "<" * (len(kept) - 1) + "i" * times[0] + ">"
    for at, read in enumerate(times[1:], 1):
        plus = "+" if at == len(kept) - 1 else ""
        yield before + "i" * read + plus + "<"
        before = ">>"
    # The trailing ignored inputs land on the emptied cell left of the count.
    yield "i" * (n - 1 - kept[-1]) + ">"


def _gap_cells(lookup: Tape) -> str:
    return "".join("+" * cell + "<" for cell in reversed(lookup.cells))


def _gap_plan(lookup: Tape, projection: InputProjection, band: Band) -> None:
    band.table(_gap_cells(lookup), down=True)
    *loops, walk = _gap_reads(projection)
    for before in loops:
        assert band.end is not None
        band.flow(before, down=band.end[0] == 0, end_down=True)
        band.loop("->++<", 0)
    band.flow(walk, down=True, end_down=True)
    band.walk()


def tape_plan(
    lookup: Tape,
    projection: InputProjection,
    height: int,
    unit: int,
    limit: int | None = None,
) -> CanvasPlan:
    """Plan ``lookup`` over at least two kept inputs, ``height`` rows between its lines.

    One wider than it is tall and than ``limit`` is given up part drawn.
    """
    band = Band(height, unit, limit)
    if lookup.gaps:
        _gap_plan(lookup, projection, band)
        return band.plan()
    for before, body, carry in _loops(lookup, projection.kept):
        band.flow(before, down=True, end_down=True)
        band.loop(body, carry)
    mark, ignored, cells = _after(lookup, projection)
    band.mark(mark)
    if ignored:
        band.flow(ignored, down=False, end_down=False)
    band.table(cells, down=bool(ignored))
    band.scan(paired=lookup.paired)
    return band.plan()


def tall(lookup: Tape, unit: int) -> int:
    """The height for the least pixels, near enough.

    The best is near ``sqrt(cells) / 5`` units over the least: 3 at 255 cells,
    5 to 8 at 1,000 and 12 at 3,000.  More would not keep the area linear: strands
    of ones and of zeros in turn do not nest, and take 3,491 pixels a row at 15
    inputs, 2,283 with the bound (docs/proofs/line-sharing.md).  Two rows a cell
    are best near the least, and the walk of zero runs a unit over it (random n=8:
    0.93 of the area at the least, 0.95 of a unit more).  Each height leaves a full
    strand two fifths of a unit over: strands drawn down and up then have their
    sideways legs on different rows (n=12 random 1847: 4,502,132 pixels, 4,573,170
    with nothing over, 2026-12-26).
    """
    least = least_height(
        unit, paired=lookup.paired, doubled=lookup.doubled, gaps=lookup.gaps
    )
    least += (2 * unit // 5 + 2 * _straight(unit) - least) % unit
    if lookup.paired:
        return least
    if lookup.gaps:
        return least + unit
    return least + min(12, isqrt(len(lookup.cells)) // 5) * unit


def squarer(
    lookup: Tape, projection: InputProjection, unit: int, square: int
) -> Iterator[CanvasPlan]:
    """Plan at growing heights until one is taller than wide, or than ``square``."""
    least = least_height(
        unit, paired=lookup.paired, doubled=lookup.doubled, gaps=lookup.gaps
    )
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


def _loop(rest: Node, ops: str, carry: int = 0) -> Node:
    """Run ``ops``, then move the cell ``carry`` left, while it is nonzero."""
    body = chain(*ops)
    test = Node("?", zero=rest, nonzero=body)
    end = last(body)
    if carry:
        there, back = "<" * carry, ">" * carry
        moved = chain(*there)
        end.next = _loop(moved, f"-{there}+{back}")
        end = last(moved)
    end.goto = test
    return test


def _scan(then: Node, tests: int) -> Node:
    """Move right past each cell that ``tests`` tests run out."""
    back = Node(">")
    for at in range(tests):
        then = Node("?", zero=back, nonzero=Node("-", next=then) if at else then)
    back.goto = then
    return then


def _gap_graph(lookup: Tape, projection: InputProjection) -> Node:
    """The nodes of :func:`gaps`: the table, the reads and the walk."""
    walk = Node(">")
    again = Node("?")
    walk.next = again
    counted = Node("?", zero=chain("o"), nonzero=Node("", goto=walk))
    carried = Node("?", zero=chain("+", "o"), nonzero=Node("", goto=walk))
    again.nonzero = follow("-<-", counted)
    again.zero = follow("<-", _loop(Node(">", next=carried), "->+<"))
    *loops, entry = _gap_reads(projection)
    rest = follow(entry, walk)
    for before in reversed(loops):
        rest = follow(before, _loop(rest, "->++<"))
    return follow(_gap_cells(lookup), rest)


def tape_graph(lookup: Tape, projection: InputProjection) -> Node:
    """The drawn program's nodes."""
    if lookup.gaps:
        return _gap_graph(lookup, projection)
    if lookup.paired:
        zero, one, more = (chain(*ops) for ops in _PRINTS)
        then = Node("?", zero=one, nonzero=more)
        then = Node("?", zero=one, nonzero=Node("-", next=then))
        then = Node("?", zero=zero, nonzero=Node("-", next=then))
        scan = _scan(Node("-", next=then), 4)
    else:
        scan = _scan(chain("-", "o"), 2)
    mark, ignored, cells = _after(lookup, projection)
    # Move right to the first cell that is not zero.
    home = Node("?", nonzero=follow(ignored + cells, scan))
    home.zero = Node(">", goto=home)
    rest = follow(mark, home)
    for before, body, carry in reversed([*_loops(lookup, projection.kept)]):
        rest = follow(before, _loop(rest, body, carry))
    return rest
