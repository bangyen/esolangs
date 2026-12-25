r"""The default dialect's walk: a block of cells a state, in a loop.

The second grid holds the inputs a column apart, then an ``A``, over a row that
ends in ``/`` and has a ``\%`` for each input::

    0 1 1 0 A
    \%\%\%\%/

A block climbs onto the next cell, reads the input there and compares it::

    /|-\    a match swaps, turns on the row below, and its % swaps back
    |!1A    the A's comes back west, to print the state's answer
       0    a 0's comes back east
       |
       \|   a 1 goes on south; both end on the %
    \

The exits head east to the next state's column, which brings them to the row
under its block and in from the west.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import accumulate
from typing import NamedTuple

from esolangs.generation.machine import STATES, Machine, machine
from esolangs.languages.b_tapemark.builder import Builder

#: A block's rows, the answer left out.
_BLOCK = ("/|-\\", "|! A", "   0", "   |", "   \\|", "\\")
_ROWS = len(_BLOCK)
#: The first column the exits turn in, east of every block.
_LANES = 5


class _Lane(NamedTuple):
    """The way to a state from the exits above its entry, or from those below."""

    state: int
    down: bool


class _Plan(NamedTuple):
    """Where the exits to each state lie; state ``s`` is entered by ``_entry(s)``."""

    answers: tuple[bool | None, ...]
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


def walks(table: str, n: int, best: int, *, balance: bool = False) -> list[str]:
    """Return the walk of ``table`` if it may take under ``best`` cells.

    With ``balance``, also with its marks drawn as wide as twice its height.
    """
    # A block is six rows, six columns with a lane.
    found = machine(table, min(STATES, best // (_ROWS * 6)))
    if found is None:
        return []
    plan = _plan(found)
    height, marks = _ROWS * len(plan.answers), _marks(n)
    if height * (_LANES + plan.lanes) >= best:
        return []
    columns = _columns(plan)
    size = _LANES + 1 + max(columns.values())
    widths = {size}
    if balance:
        longest = sum(map(len, marks)) + 2
        widths.add(max(size, min(2 * height + 8, longest)))
    return [_draw(plan, columns, marks, width) for width in sorted(widths)]


def _entry(state: int) -> int:
    """Return the row under a state's block."""
    return _ROWS * state + _ROWS - 1


def _plan(found: Machine) -> _Plan:
    """Send each exit up or down to its state's entry, the blocks stacked."""
    exits: defaultdict[_Lane, list[int]] = defaultdict(list)
    exits[_Lane(found.start, down=True)].append(-1)
    for state, moves in enumerate(zip(*found.moves, strict=True)):
        for bit, to in enumerate(moves):
            if to is not None:
                row = _entry(state) - 3 + 2 * bit
                exits[_Lane(to, row < _entry(to))].append(row)
    spans = {
        lane: (min(*rows, _entry(lane.state)), max(*rows, _entry(lane.state)))
        for lane, rows in exits.items()
    }
    stars = {
        state: lane
        for state, to in enumerate(found.moves[1])
        if to is not None
        and to < state
        and max(exits[lane := _Lane(to, down=False)]) >= _entry(state)
    }
    return _Plan(found.answers, dict(exits), spans, stars)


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


def _draw(
    plan: _Plan,
    columns: dict[_Lane, int],
    marks: list[str],
    width: int,
) -> str:
    """Draw the marks over the blocks, and the lanes beside them."""
    b = Builder()
    for state, answer in enumerate(plan.answers):
        top = _ROWS * state
        for at, cells in enumerate(_BLOCK):
            b.row(0, top + at, cells)
        b.put(2, top + 1, "1" if answer else "0")
    for lane, rows in plan.exits.items():
        # Each exit's turn, skipped by the beams of those further off.
        x, step = _LANES + columns[lane], -1 if lane.down else 1
        for row in rows:
            b.put(x, row, "\\" if lane.down else "/")
            if row != (min(rows) if lane.down else max(rows)):
                b.put(x, row + step, "*")
        entry = _entry(lane.state)
        b.put(x, entry, "/" if lane.down else "\\")
        other = columns.get(_Lane(lane.state, not lane.down), 0)
        if other > columns[lane]:
            for skip in _skips(plan, columns, lane.state, columns[lane]):
                b.put(_LANES + skip, entry, "*")
    _mark(b, marks, width)
    return b.render()


def _marks(n: int) -> list[str]:
    """Return what runs under the ``A``; ``<`` steps the marker a column west."""
    return ["*/", "<", *["*%", "<", "*\\", "<"] * n]


def _snake(marks: list[str], room: int) -> list[str]:
    """Fold ``marks`` into rows by turns west and east, each as the beam meets it.

    A step waits for a row that heads west; the row between holds what fits.
    """
    rows = [""]
    for mark in marks:
        while len(rows[-1] + mark) > room or (mark == "<" and len(rows) % 2 == 0):
            rows.append("")
        rows[-1] += mark
    return [row.replace("<", "|") for row in rows]


def _mark(b: Builder, marks: list[str], width: int) -> None:
    """Snake the marks above the blocks: the ``A``, then back west under it."""
    rows = _snake(marks, width - 2)
    y = -len(rows) - 3
    b.row(0, y, ">*A")
    b.put(width - 1, y, "\\")
    b.put(width - 1, y + 1, "|")
    b.put(width - 1, y + 2, "/")
    for at, line in enumerate(rows):
        y = at - len(rows) - 1
        # Out of this row and into the next.
        if at % 2:
            b.row(1, y, line)
            b.put(width - 1, y, "\\")
            b.put(width - 1, y + 1, "/")
        else:
            b.row(width - 1 - len(line), y, line[::-1])
            b.put(0, y, "/")
            b.put(0, y + 1, "\\")
