r"""The default dialect's walk: a block of cells a state, in a loop.

The second grid holds a row the inputs are read into, a column apart, over a
row of ``\%`` pairs, one an input, and then the end's marks::

    . . . . !0!     . is read into
    \%\%\%\%\1!     a 0 or 1 trade places where most states answer 1

A block climbs onto the next cell to read, tests it, reads and compares::

    /|%\      % leaves for the second grid from the end's mark, heading east
    |  -      onto 0!
       0      a 0 swaps, turns on its pair's \, and its % swaps back: east
       |
       \|     a 1 goes on south; both end on the pair's %
    \

A state of the other answer turns first, so its ``%`` leaves south, onto
``\1!``.  The exits head east to the next state's column, which brings them to
the row under its block and in from the west.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import accumulate, pairwise
from typing import NamedTuple

from esolangs.generation.machine import Machine, numberings
from esolangs.languages.b_tapemark.builder import Builder

_BLOCK = ("/|%\\", "|  -", "   0", "   |", "   \\|", "\\")
_LATE = ("/|\\", "| %", "  -", "  0", "  |", "  \\|", "\\")
#: The first column the exits turn in, east of every block.
_LANES = 5
#: The start's row of marks and its turn.
_HEAD = 10


class _Lane(NamedTuple):
    """The way to a state from the exits above its entry, or from those below."""

    state: int
    down: bool


class _Plan(NamedTuple):
    """Where the blocks, their exits and the lanes to them lie."""

    #: Each block's top row, and the row past the last.
    tops: list[int]
    #: The rows of the exits that take a lane, and the rows it spans.
    exits: dict[_Lane, list[int]]
    spans: dict[_Lane, tuple[int, int]]
    #: The lane from below that has a ``*`` in a state's entry row, if any.
    stars: dict[int, _Lane]

    @property
    def lanes(self) -> int:
        """Return the most lanes that pass one row."""
        steps = [(low, 1) for low, _ in self.spans.values()]
        steps += [(high + 1, -1) for _, high in self.spans.values()]
        return max(accumulate(step for _, step in sorted(steps)))


def walk(found: Machine, n: int, best: int, *, balance: bool = False) -> list[str]:
    """Return the walk of ``found`` over ``n`` inputs, if under ``best`` cells.

    With ``balance``, another with its marks drawn as wide as twice the height.
    """
    yes = sum(map(bool, found.answers)) * 2 > len(found.answers)
    plan = min(
        (
            _plan(one, [bool(answer) != yes for answer in one.answers])
            for one in numberings(found)
        ),
        key=lambda plan: plan.lanes,
    )
    height, marks = plan.tops[-1], _marks(n, "10" if yes else "01")
    if height * max(_HEAD, _LANES + plan.lanes) >= best:
        return []
    columns = _columns(plan)
    size = max(_HEAD, _LANES + 1 + max(columns.values()))
    wide = min(2 * height + 8, sum(map(len, marks)) + 2)
    widths = {size, max(size, wide)} if balance else {size}
    return [_draw(plan, columns, marks, width) for width in sorted(widths)]


def _plan(found: Machine, late: list[bool]) -> _Plan:
    """Stack the blocks and send each exit up or down to its state's entry."""
    tops = [0, *accumulate(6 + turned for turned in late)]
    entry = [top - 1 for top in tops[1:]]
    exits: defaultdict[_Lane, list[int]] = defaultdict(list)
    exits[_Lane(found.start, down=True)].append(-1)
    for state, moves in enumerate(zip(*found.moves, strict=True)):
        for bit, to in enumerate(moves):
            if to is not None:
                row = entry[state] - 3 + 2 * bit
                exits[_Lane(to, row < entry[to])].append(row)
    spans = {
        lane: (min(*rows, entry[lane.state]), max(*rows, entry[lane.state]))
        for lane, rows in exits.items()
    }
    stars = {
        state: lane
        for state, row in enumerate(entry)
        for to in [found.moves[1][state]]
        if to is not None
        and not (lane := _Lane(to, row - 1 < entry[to])).down
        and max(exits[lane]) >= row
    }
    return _Plan(tops, dict(exits), spans, stars)


def _skips(plan: _Plan, columns: dict[_Lane, int], state: int, inner: int) -> list[int]:
    """Return where a beam west to ``state``'s block skips its ``inner`` lane.

    An exit that a lane from below skips leaves a ``*`` on its next row; met
    two short of the turn, it puts the beam past the ``*`` that skips.
    """
    met = state in plan.stars and columns.get(plan.stars[state]) == inner + 2
    return [inner + 1, inner + 3] if met else [inner + 1]


def _columns(plan: _Plan) -> dict[_Lane, int]:
    """Give each lane the first column free of others that lets beams skip."""
    columns: dict[_Lane, int] = {}
    ends: list[int] = []
    met: defaultdict[_Lane, list[int]] = defaultdict(list)
    for state, lane in plan.stars.items():
        met[lane].append(state)

    def apart(state: int) -> bool:
        lanes = (_Lane(state, down=True), _Lane(state, down=False))
        pair = [columns[lane] for lane in lanes if lane in columns]
        return len(pair) < 2 or max(pair) not in _skips(plan, columns, state, min(pair))

    for lane in sorted(plan.spans, key=plan.spans.__getitem__):
        low, high = plan.spans[lane]
        ends += [-2] * (2 * len(plan.spans) + 4 - len(ends))
        for column, end in enumerate(ends):
            columns[lane] = column
            if end < low and all(map(apart, (lane.state, *met[lane]))):
                ends[column] = high
                break
        else:
            raise AssertionError("no column is free")
    return columns


def _draw(plan: _Plan, columns: dict[_Lane, int], marks: list[str], width: int) -> str:
    """Draw the marks over the blocks, and the lanes beside them."""
    b = Builder()
    for top, below in pairwise(plan.tops):
        for at, cells in enumerate(_BLOCK if below - top == len(_BLOCK) else _LATE):
            b.row(0, top + at, cells)
    for lane, rows in plan.exits.items():
        # Each exit's turn, skipped by the beams of those further off.
        x, step = _LANES + columns[lane], -1 if lane.down else 1
        for row in rows:
            b.put(x, row, "\\" if lane.down else "/")
            if row != (min(rows) if lane.down else max(rows)):
                b.put(x, row + step, "*")
        entry = plan.tops[lane.state + 1] - 1
        b.put(x, entry, "/" if lane.down else "\\")
        other = columns.get(_Lane(lane.state, not lane.down), 0)
        if other > columns[lane]:
            for skip in _skips(plan, columns, lane.state, columns[lane]):
                b.put(_LANES + skip, entry, "*")
    _mark(b, marks, width)
    return b.render()


def _marks(n: int, digits: str) -> list[str]:
    """Return the second grid's marks from the east end, each by its step."""
    head = f">*!|*{digits[0]}|*!"
    return [
        head,
        "*!",
        "|",
        "*" + digits[1],
        *["|", "*\\", "|", "*%"] * n,
        "|",
        "*\\",
        "|",
    ]


def _mark(b: Builder, marks: list[str], width: int) -> None:
    """Write the marks above the blocks, the last beam turning west of all lanes."""
    lines = [""]
    for mark in marks[1:]:
        if len(lines[-1] + mark) > width - 2:
            lines.append("")
        lines[-1] += mark
    y = -2 * len(lines) - 2
    b.row(width - _HEAD, y, marks[0] + "\\")
    b.put(width - 1, y + 1, "|")
    for line in lines:
        y += 2
        b.row(width - 1 - len(line), y, line[::-1] + "/")
        b.put(0, y, "/")
        b.put(0, y + 1, "\\")
        if y < -2:
            b.put(width - 1, y + 1, "\\")
