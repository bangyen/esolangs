"""Tape lookup: the inputs move the pointer, one drawn strand holds the table.

Cell 0 is set to 1.  Each address bit of weight ``w`` moves ``w`` cells left
if it is 1, in a loop that clears it.  A loop then returns to cell 0, the table
runs left from it, added to what is there, and a scan back right finds the
marked cell, the only one too large to run out.

Through :data:`_BIT_INPUTS` inputs a cell holds one row and the marked one 2
more: two decrements leave the answer.  Past that a cell holds two, 0 to 3.
The last input ``x`` stays in the cell reached, which gains 4, so after its
decrements it holds ``x`` plus its entry, whose answer is ``_ANSWERS`` there.
From nine inputs the first four address bits are counted into one cell, which
hops a sixteenth of the table a pass: five strides drawn instead of fifteen.
With two rows a cell the complement's entries also race, the decode printing
each answer's NOT: AND's ``00`` pairs cost three ``+`` against ``11``'s one
(n=8 AND 772,800 -> 553,920 pixels).

A table with kept inputs it cannot tell apart also draws a tally (``tally``):
such inputs share a weight, so the pointer ends at a count a class and the
strand holds only the outputs by it, a cell each ([ablations.class_weights]).
A negative weight moves back right, from a start that many cells left.
One symmetric in them weighs every input 1 (n=12 majority 5,519,400 -> 193,120
pixels).  Where the leading inputs leave only two tables, one lookup finds which
and a second starts from its marked cell (:func:`split_plan`).

The drawing is one path folded into vertical strands between two lines.  A
``<`` ends on a sideways leg and a ``+`` run on a diagonal, so table cells
need no straight between them: ``u(1+v)`` pixels down, ``u*v`` across.  Every
strand leans the same way and is placed as far left as its rows allow.

Size:
    about 1,500 pixels per row of a random table at unit 20, and 300,000.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
from functools import cache, partial
from itertools import count, pairwise
from math import isqrt
from operator import sub

from esolangs.generation.projection import (
    InputProjection,
    SplitLookup,
    WeightedLookup,
    counted_lookups,
    signed_lookups,
    split_lookups,
)

from .layout import Node, _op_segments, _rotate, chain
from .render import _UNIT, Canvas, _arrowhead, _tip
from .shared import CanvasPlan
from .small_tree import _MARGIN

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
#: The answer for the last input plus the entry: each pair of answers is two
#: neighbours here, so both values of the input read one entry.
_ANSWERS = "01100"
_ENTRIES = {_ANSWERS[v : v + 2]: v for v in range(4)}
#: With ``flip`` the cells store the complement's entries and the decode
#: prints each answer's NOT: an entry is its ``+`` count, and AND's ``00``
#: pairs cost 3 where the complement's ``11`` cost 1.
_FLIPPED = str.maketrans("01", "10")
#: Most kept inputs whose rows take a cell each; two rows a cell need a scan of
#: 286 rows against 110, and win from eight (seed 1847: 753,000 px to 821,508).
_BIT_INPUTS = 7
#: Address bits counted into one cell: 4 beats 0, 2, 3 and 5 from n=9 to 12.
#: The counter's loops take their columns at any height, so plain moves win at
#: eight inputs and in every balanced drawing.
_COUNTED = 4
_PLAIN_INPUTS = 8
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


def least_height(inputs: int, unit: int) -> int:
    """Rows between the two lines that the scan for ``inputs`` kept needs."""
    straight = _straight(unit)
    if inputs <= _BIT_INPUTS:
        return max(3 * straight + 3 * unit, 4 * straight + 2 * unit + 2)
    return 9 * straight + 7 * unit + 2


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


class _TooWideError(Exception):
    """The drawing is wider than it is tall, and than ``limit``."""


class _Band:
    """Strokes placed left to right between row 0 and row ``height``."""

    def __init__(self, height: int, unit: int, limit: int | None = None) -> None:
        self.height, self.unit = height, unit
        #: The column past which the drawing is given up, if any.
        self.limit = None if limit is None else max(limit, height + 4 * unit)
        self.straight = _straight(unit)
        self.strokes: list[Stroke] = []
        # The arrowhead faces down from (0, 0).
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
            raise _TooWideError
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
        """Loop ``-`` and ``weight`` moves left while the cell is nonzero."""
        step = _LEFT if weight > 0 else _RIGHT
        self.loop([("-", 1), *[step] * abs(weight)], 0, self.height)

    def hop(self, stride: int) -> None:
        """Loop ``-`` and carry what is left of the cell ``stride`` cells left."""
        self.loop([("-", 1)], 0, self.height, [_LEFT] * stride)

    def loop(
        self, body: list[Token], top: int, foot: int, stride: list[Token] | None = None
    ) -> None:
        """Loop ``body``, then the carry of ``stride`` if any, while nonzero.

        The test is at the top of a rising stem.  Its left arm runs back over
        the body, which rejoins the stem near the foot; zero leaves right.
        """
        column = self.column
        low, high = foot - self.straight - _CLEAR, top + _CLEAR
        self.end = None
        first = self._fold(body, top, high, low)
        if stride is not None:
            back = [(">", times) for _, times in stride]
            self.loop([("-", 1), *stride, ("+", 1), *back], high, low)
            self._fold(stride, high, high, low)
        stem = self.place([[(foot, 0), (top, 0)]], max(self.column, column))
        self.ink([(foot, column), (foot, stem)])
        self.ink([(low, self.column), (low, stem)])
        self.ink([(top, first), (top, stem)])
        self.end = top, stem

    def _fold(self, tokens: list[Token], top: int, high: int, low: int) -> int:
        """Fold ``tokens`` down to ``low``, the first from ``top``; its column."""
        parts = _cut(tokens, low - high, self.unit)
        if not len(parts) % 2:
            parts.append([])
        first = self.strand(parts[0], top, low, down=True)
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
        if self.end is None:
            shift = self.place(strokes)
        else:
            column = self.column
            shift = self.place(strokes, column)
            self.ink([(0, column), (0, shift)])
        self.end = height, foot[1] + shift

    def scan(self, *, bit: bool, flip: bool = False, found: bool = False) -> None:
        """Draw the scan and what prints: a rising staircase of tests.

        With ``found`` the path leaves on the answer in its cell instead.
        """
        unit, straight, height = self.unit, self.straight, self.height
        rise = straight + unit
        step = rise + straight
        row, column = height - step - 2, step + 2 * straight
        strokes: list[Stroke] = [[(height, 0), (row, 0), (row, column)]]
        # A zero moves right and rejoins the approach.
        corner = row + step, column
        back = _draw([_RIGHT], corner, _WEST, unit)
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

        def finish(tokens: list[Token], top: int) -> None:
            """Draw what nonzero does after the last test, over ``top`` and down."""
            side = column + unit + _GAP + straight
            strokes.append([(row, column), (top, column), (top, side)])
            strokes.append(_draw(tokens, (top, side), _DOWN, unit))

        if bit:
            join()
            last = [("-", 1)] if found else [("-", 1), ("o", 1)]
            rows = sum(_rows(token, unit) + straight for token in last) + straight
            finish(last, min(row - straight, height - rows))
        else:
            # Answers for 0, 1 or 2 left, then for more: the cell behind
            # was scanned to zero, so ``o`` there prints 0.
            zero, ones, more = (
                ([("+", 1), ("o", 1)], [("o", 1)], [_LEFT, ("+", 1), ("o", 1)])
                if flip
                else ([("o", 1)], [("+", 1), ("o", 1)], [_LEFT, ("o", 1)])
            )
            for _ in range(3):
                join()
            _, test = climb()
            strokes.append(_draw(zero, test, _DOWN, unit))
            _, test = climb(unit * len(zero) + _GAP)
            landing = test[0] + straight, test[1]
            strokes += [[test, landing], _draw(ones, landing, _DOWN, unit)]
            join()
            finish(more, row - straight)
        column = self.column
        shift = self.place(strokes, column)
        self.ink([(height, column), (height, shift)])
        if found:
            y, x = strokes[-1][-1]
            self.ink([(y, x + shift), (height, x + shift)])
            self.end = height, x + shift

    def plan(self) -> CanvasPlan:
        """Plan the canvas: the strokes and the arrowhead inside ``_MARGIN``."""
        unit, tip = self.unit, _tip(self.unit)
        rows = [y for stroke in self.strokes for y, _ in stroke]
        columns = [x for stroke in self.strokes for _, x in stroke]
        top = _MARGIN - min(-tip, *rows)
        left = _MARGIN - min(-tip, *columns)
        width = max(columns) + left + _MARGIN + 1
        height = max(rows) + top + _MARGIN + 1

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


def _table(core: str, *, bit: bool = True, flip: bool = False) -> list[Token]:
    """The table's cells, of one row if ``bit`` or two, a 0 as a bare move."""
    size = 1 if bit else 2
    tokens = []
    for at in range(0, len(core), size):
        tokens.append(_LEFT)
        cell = core[at : at + size]
        if flip:
            cell = cell.translate(_FLIPPED)
        if entry := int(cell) if size == 1 else _ENTRIES[cell]:
            tokens.append(("+", entry))
    return tokens


def tape_plan(
    core: str,
    n: int,
    kept: tuple[int, ...],
    height: int,
    unit: int,
    *,
    counted: bool = False,
    flip: bool = False,
    tally: Sequence[int] = (),
    limit: int | None = None,
) -> CanvasPlan:
    """Plan the lookup of ``core`` over at least two ``kept`` inputs of ``n``.

    ``flip`` (two rows a cell only) stores the complement and prints NOT.
    ``tally`` weighs the kept inputs, ``core`` the outputs by sum, a cell each.
    """
    band = _Band(height, unit, limit)
    bit = bool(tally) or len(kept) <= _BIT_INPUTS
    reads = [[("i", 1)] * times for times in _reads(kept)]
    last = [] if bit else reads.pop()
    # Every negative weight's inputs count from here back right.
    tokens: list[Token] = [("+", 1), _LEFT, *[_LEFT] * _taken(tally)]
    if counted:
        # The counter is the first address cell; its bits land left of it.
        high, reads = reads[:_COUNTED], reads[_COUNTED:]
        tokens.append(_LEFT)
        for level, read in enumerate(high):
            band.flow([*tokens, *read], down=True, end_down=True)
            weight = 1 << _COUNTED - 1 - level
            band.loop([("-", 1), _RIGHT, ("+", weight), _LEFT], 0, height)
            tokens = []
        band.flow([_RIGHT], down=True, end_down=True)
        band.hop(1 << len(reads))
    for level, read in enumerate(reads):
        band.flow([*tokens, *read], down=True, end_down=True)
        band.move(tally[level] if tally else 1 << len(reads) - 1 - level)
        tokens = []
    band.mark([*last, ("+", 2 if bit else 4), _RIGHT])
    # Cell 0 has done its work, so the trailing ignored inputs land there.
    trailing = [("i", 1)] * (n - 1 - kept[-1])
    band.flow([*trailing, *_table(core, bit=bit, flip=flip)], down=False, end_down=True)
    band.scan(bit=bit, flip=flip)
    return band.plan()


def _room(core: str) -> int:
    """The most one-row cells worth drawing: ``core`` two rows a cell takes T/2."""
    return max(1 << _BIT_INPUTS, len(core) // 2)


def split_plan(
    split: SplitLookup,
    n: int,
    kept: tuple[int, ...],
    height: int,
    unit: int,
    limit: int | None = None,
) -> CanvasPlan:
    """Plan two one-row-a-cell lookups, the second from the cell the first marked.

    That cell holds the bit and those left of it are run out.  The cell on its
    right, an entry or cell 0, gains one and is where the second returns to.
    """
    first, state, second = split
    band = _Band(height, unit, limit)
    reads = [[("i", 1)] * times for times in _reads(kept)]
    lead = _lead(split)
    tokens: list[Token] = [("+", 1), _LEFT, *[_LEFT] * _taken(first.weights)]
    for weight, read in zip(first.weights[:lead], reads, strict=False):
        band.flow([*tokens, *read], down=True, end_down=True)
        band.move(weight)
        tokens = []
    band.mark([("+", 2), _RIGHT])
    band.flow(_table(first.table), down=False, end_down=True)
    band.scan(bit=True, found=True)
    band.flow([_RIGHT, ("+", 1), _LEFT], down=False, end_down=True)
    band.move(state)
    tokens = [_LEFT] * _taken(second.weights)
    for weight, read in zip(second.weights[lead:], reads[lead:], strict=True):
        band.flow([*tokens, *read], down=True, end_down=True)
        band.move(weight)
        tokens = []
    band.mark([("+", 2), _RIGHT])
    trailing = [("i", 1)] * (n - 1 - kept[-1])
    band.flow([*trailing, *_table(second.table)], down=False, end_down=True)
    band.scan(bit=True)
    return band.plan()


def split_graph(split: SplitLookup, n: int, kept: tuple[int, ...]) -> Node:
    """:func:`split_plan`'s nodes."""
    first, state, second = split
    reads, lead = list(_reads(kept)), _lead(split)

    def lookup(
        weights: Sequence[int], reads: Sequence[int], cells: str, last: Node
    ) -> Node:
        rest = _follow("++>", _home(_follow(cells, _scan(last, 2))))
        for weight, times in zip(reversed(weights), reversed(reads), strict=True):
            rest = _follow("i" * times, _loop(rest, _moves(weight)))
        return rest

    cells = "i" * (n - 1 - kept[-1]) + _text(_table(second.table))
    rest = lookup(second.weights[lead:], reads[lead:], cells, chain("-", "o"))
    rest = _loop(_follow("<" * _taken(second.weights), rest), _moves(state))
    rest = _follow("->+<", rest)
    rest = lookup(first.weights[:lead], reads[:lead], _text(_table(first.table)), rest)
    return _follow("+<" + "<" * _taken(first.weights), rest)


def _lead(split: SplitLookup) -> int:
    """How many inputs the first lookup reads."""
    return max(i for i, weight in enumerate(split.first.weights) if weight) + 1


def split_plans(
    projection: InputProjection,
    unit: int,
    *,
    square: int | None = None,
    beat: int = _FAR,
) -> Iterator[tuple[CanvasPlan, SplitLookup]]:
    """Plan each split of the table into two one-row-a-cell lookups."""
    n, kept, core = projection
    places = tuple(1 << k for k in reversed(range(len(kept))))
    for found, state, second in split_lookups(WeightedLookup(places, core), _cells):
        if max(len(found.table), len(second.table)) > _room(core):
            continue
        first = found
        if state < 0:
            # The complement's bit moves left where this one moved back.
            first = found._replace(table=found.table.translate(_FLIPPED))
        split = SplitLookup(first, abs(state), second)
        for plan in _heights(
            partial(split_plan, split, n, kept, unit=unit),
            unit,
            cells=len(found.table) + len(second.table),
            square=square,
            beat=beat,
        ):
            beat = min(beat, plan.area)
            yield plan, split


def _cells(lookup: WeightedLookup) -> int:
    """Price an index by its cells, their ``+`` and its moves."""
    return len(lookup.table) + lookup.table.count("1") + sum(map(abs, lookup.weights))


def _follow(ops: str, rest: Node) -> Node:
    """Run ``ops``, then ``rest``."""
    if not ops:
        return rest
    head = chain(*ops)
    _last(head).next = rest
    return head


def _loop(rest: Node, ops: str, carry: int = 0) -> Node:
    """Run ``ops``, then carry the cell ``carry`` left, while nonzero."""
    test = Node("?", zero=rest)
    test.nonzero = body = chain(*ops)
    if carry:
        moved = chain(*"<" * carry)
        _last(moved).goto = test
        _last(body).next = _loop(moved, "-" + "<" * carry + "+" + ">" * carry)
    else:
        _last(body).goto = test
    return test


def _moves(weight: int) -> str:
    return "-" + "<" * weight + ">" * -weight


def _home(rest: Node) -> Node:
    """Move right to the first cell that is not zero."""
    test = Node("?", nonzero=rest)
    test.zero = Node(">", goto=test)
    return test


def _scan(last: Node, tests: int) -> Node:
    """Move right past each cell that ``tests`` decrements run out."""
    back = Node(">")
    for at in range(tests):
        last = Node("?", zero=back, nonzero=last)
        if at < tests - 1:
            last = Node("-", next=last)
    back.goto = last
    return last


def _text(tokens: Iterable[Token]) -> str:
    return "".join(op * times for op, times in tokens)


def tape_graph(
    core: str,
    n: int,
    kept: tuple[int, ...],
    *,
    counted: bool = False,
    flip: bool = False,
    tally: Sequence[int] = (),
) -> Node:
    """The drawn program's nodes."""
    bit = bool(tally) or len(kept) <= _BIT_INPUTS
    if bit:
        test = chain("-", "o")
    else:
        zero, ones, more = ("+o", "o", "<+o") if flip else ("o", "+o", "<o")
        one = chain(*ones)
        test = Node("?", zero=one, nonzero=chain(*more))
        test = Node("?", zero=one, nonzero=Node("-", next=test))
        test = Node(
            "-", next=Node("?", zero=chain(*zero), nonzero=Node("-", next=test))
        )
    test = _scan(test, 2 if bit else 4)
    cells = _text(_table(core, bit=bit, flip=flip))
    home = _home(_follow("i" * (n - 1 - kept[-1]) + cells, test))
    reads = list(_reads(kept))
    last = 0 if bit else reads.pop()
    rest = _follow("i" * last + "+" * (2 if bit else 4) + ">", home)
    high = reads[:_COUNTED] if counted else []
    reads = reads[len(high) :]
    weights = tally or [1 << level for level in reversed(range(len(reads)))]
    for weight, times in zip(reversed(weights), reversed(reads), strict=True):
        rest = _follow("i" * times, _loop(rest, _moves(weight)))
    if high:
        rest = _follow(">", _loop(rest, "-", 1 << len(reads)))
    for level, times in enumerate(reversed(high)):
        rest = _follow("i" * times, _loop(rest, "->" + "+" * (1 << level) + "<"))
    return _follow("+<<" if high else "+<" + "<" * _taken(tally), rest)


def _taken(tally: Sequence[int]) -> int:
    """The most a tally's negative weights take off its count."""
    return -sum(weight for weight in tally if weight < 0)


def tally_plans(
    projection: InputProjection,
    unit: int,
    *,
    square: int | None = None,
    beat: int = _FAR,
) -> Iterator[tuple[CanvasPlan, WeightedLookup]]:
    """Plan the tally of a table with interchangeable kept inputs, with its lookup.

    The heights are the one-row-a-cell lookup's (:func:`tape_plans`).
    """
    n, kept, core = projection
    if len(kept) < 2:
        return
    places = tuple(1 << k for k in reversed(range(len(kept))))
    projected = WeightedLookup(places, core)
    found = dict.fromkeys((*counted_lookups(projected), *signed_lookups(projected)))
    lookups = [lookup for lookup in found if len(lookup.table) <= _room(core)]
    for lookup in sorted(lookups, key=_cells):
        for plan in _heights(
            partial(tape_plan, lookup.table, n, kept, unit=unit, tally=lookup.weights),
            unit,
            cells=len(lookup.table),
            square=square,
            beat=beat,
        ):
            beat = min(beat, plan.area)
            yield plan, lookup


def _heights(
    plan_at: Callable[..., CanvasPlan],
    unit: int,
    *,
    cells: int,
    square: int | None,
    beat: int = _FAR,
) -> Iterator[CanvasPlan]:
    """Plan a one-row-a-cell lookup at a few heights, or as :func:`_squarer`.

    Past 128 ``cells`` the best is near ``sqrt(cells) / 5`` units over the
    least: 3 at 255, 5 to 8 at 1,000, 12 at 3,000 and 10 to 24 at 8,000.  One
    too wide to be under ``beat`` in area is given up part drawn.
    """
    least = least_height(2, unit)
    if square is not None:
        yield from _squarer(plan_at, least, square)
        return
    tall = isqrt(cells) // 5
    near = (tall, tall + 1 + tall // 4, tall - 1)
    for extra in range(5) if cells <= 1 << _BIT_INPUTS else near:
        height = least + extra * unit
        try:
            plan = plan_at(height, limit=beat // height)
        except _TooWideError:
            continue
        beat = min(beat, plan.area)
        yield plan


def _squarer(
    plan_at: Callable[..., CanvasPlan], least: int, square: int, near: int = 0
) -> Iterator[CanvasPlan]:
    """Plan at growing heights until one is taller than wide, or than ``square``.

    Those given up are skipped.  The first height is the last under ``near``:
    where that is wider than tall, a flatter one is wider yet.
    """
    first = 0
    while isqrt(least * least << first + 1) <= near:
        first += 1
    for half in count(first):
        height = isqrt(least * least << half)
        if height > square:
            return
        try:
            plan = plan_at(height, limit=square)
        except _TooWideError:
            continue
        taller = plan.height >= plan.width
        if taller and half == first > 0:
            yield from _squarer(plan_at, least, square)
            return
        square = min(square, max(plan.width, plan.height))
        yield plan
        if taller:
            return


def is_counted(kept: tuple[int, ...]) -> bool:
    """Whether the default lookup counts its first address bits."""
    return len(kept) > _PLAIN_INPUTS


def _last(node: Node) -> Node:
    """The end of a straight chain."""
    while node.next is not None:
        node = node.next
    return node


def tape_plans(
    projection: InputProjection,
    unit: int,
    *,
    square: int | None = None,
    near: int = 0,
) -> Iterator[tuple[CanvasPlan, bool]]:
    """Plan the lookup at a few heights, or with ``square`` until one is taller.

    ``square`` is the side to beat: a drawing wider than it and than its own
    height is given up part drawn, as it neither wins nor ends the race.

    Heights past the least trade shorter turns for more lean: at most 4 units
    more is best through seven inputs, and 1 past that.
    """
    n, kept, core = projection
    if len(kept) < 2:
        return
    least = least_height(len(kept), unit)
    flips = (False,) if len(kept) <= _BIT_INPUTS else (False, True)
    if square is None:
        for extra in range(5 if len(kept) <= _BIT_INPUTS else 3):
            height = least + extra * unit
            for flip in flips:
                counted = is_counted(kept)
                yield (
                    tape_plan(core, n, kept, height, unit, counted=counted, flip=flip),
                    flip,
                )
        return
    for flip in flips:
        plan_at = partial(tape_plan, core, n, kept, unit=unit, flip=flip)
        for plan in _squarer(plan_at, least, square, near):
            square = min(square, max(plan.width, plan.height))
            yield plan, flip
