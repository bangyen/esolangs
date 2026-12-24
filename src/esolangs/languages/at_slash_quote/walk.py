r"""``_@/"`` state-machine walk: the instruction pointer's block is the state.

The inputs are read down column 0, a cell each from the start, in any order,
under the last row's backquote.  Column 1 is all backquotes and the last column all
zeros, so a digit, its neighbours and the strip's end tell the pointers what
to do.  The data pointer climbs from the last input, heading left at each.
A state (:mod:`esolangs.generation.machine`) is a block of five rows::

    \||~^\`      the end's backquote turns the first \, a 0 the second
     ^     `     the end prints a 0 from the last column, or the 1 beside it
      .   `
    wire of a 0
    wire of a 1

``||`` turns the data pointer twice at a 0, so ``^`` takes it to column 1 at a
0 and to the last column else.  A wire runs west, putting the data pointer on
the next digit, and joins its next state's lane, a column that the
instruction pointer climbs, around the tile if need be, to that state's row.
A ``'`` steps it over what other paths need in its way.

Size:
    About ``(2S + 15) * (5S + 4)`` cells for S states.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.machine import Machine

#: Rows above the first state's, and rows a state.
_TOP, _ROWS = 4, 5
#: Columns past the lanes: a block, its wires' text and the two strips.
_SIDE = 15
#: What a wire runs, by the input: back onto the strip, one cell up, heading left.
_BACK = ("~~~~~^", "~~~^~~~~")


def most_states(cells: int) -> int:
    """Return the most states whose walk is under ``cells``."""
    states = 0
    while (2 * states + 2 + _SIDE) * (_ROWS * (states + 1) + _TOP) < cells:
        states += 1
    return states


def _down(cells: int) -> str:
    """Move the data pointer, heading down, that many cells down or, if negative, up."""
    return "^" * cells if cells >= 0 else f"~~~~{'^' * -cells}~~~~"


def _reads(order: Sequence[int], n: int) -> str:
    """Read the inputs of ``order`` down column 0; the others are overwritten."""
    rows = {i: row for row, i in enumerate(order)}
    text, row, last = "~~", 0, max(order)
    for i in range(last + 1):
        # An ignored input is read where the next one goes.
        to = rows[next(j for j in range(i, n) if j in rows)]
        text += _down(to - row) + ","
        row = to
    text += _down(len(order) - 1 - row)
    if idle := n - 1 - last:
        # The last cell of column 1 is never tested.
        return f"{text}~~~~~~^{',' * idle}~~~~^"
    return text + "~~"


class _Tile:
    """The tile's cells; no two paths may want a cell to differ."""

    def __init__(self, found: Machine) -> None:
        states = range(len(found.answers))
        self.height = _TOP + _ROWS * len(states)
        self.cells: dict[tuple[int, int], str] = {}
        #: Each wire's end: where it leaves its text, and its next state.
        self.ends: list[tuple[int, int, int]] = []
        # The start's lane is the last, so the reads' wire crosses none.
        order = sorted(states, key=lambda state: state == found.start)
        self.lane = {state: 2 + 2 * i for i, state in enumerate(order)}

    def put(self, x: int, y: int, text: str, dx: int = 1, dy: int = 0) -> None:
        for i, char in enumerate(text):
            at = (x + i * dx, (y + i * dy) % self.height)
            assert self.cells.setdefault(at, char) == char

    def wire(self, x: int, y: int, text: str, to: int) -> None:
        """Run ``text`` west from ``(x, y)`` to state ``to``, past what is there."""
        for char in text:
            while (x, y) in self.cells or self.cells.get((x + 1, y)) == "'":
                x -= 1
            self.put(x, y, char)
            x -= 1
        self.ends.append((x, y, to))

    def join(self) -> None:
        """Lead every wire up its state's lane."""
        for _, y, to in self.ends:
            at = self.lane[to]
            self.put(at + 1, y, "`")
            self.put(at, y - 1, "`")
            # The lane's other paths step over the turn; so row 0's text, below.
            self.put(at, y, "'")
        for at in self.lane.values():
            self.put(at, 1, "'")
        for x, y, to in self.ends:
            # The wire a row below turns into a lane that this one crosses.
            for at in range(self.lane[to] + 2, x + 1, 2):
                if (at, y) in self.cells:
                    self.put(at + 1, y, "'")


def _block(tile: _Tile, found: Machine, state: int, column: int) -> None:
    """Draw ``state``'s block, its first test in ``column``."""
    row = _TOP + _ROWS * state
    lane = tile.lane[state]
    tile.put(lane, row + 1, "``", 1, -1)
    tile.put(column, row, "\\")
    if (answer := found.answers[state]) is not None:
        tile.put(column + 1, row + 1, "^^._" if answer else "^._", 1, 1)
        # The wires step over what lies on their rows.
        tile.put(column + 4, row + 3, "''" if answer else "'", 1, 1)
    zero, one = (half[state] for half in found.moves)
    if zero is None:
        zero = one
    if one is None:
        one = zero
    if zero is None or one is None:
        return
    text, after = "~~^", "~~~~~~"
    if zero != one:
        text, after = "||~^\\", _BACK[1]
        tile.put(column + 6, row + 1, "``", 0, 1)
        tile.put(column + 5, row + 3, "`")
        tile.wire(column + 4, row + 3, _BACK[0], zero)
    tile.put(column + 1, row, text)
    tile.put(column + 6, row, "``", 1, 1)
    tile.put(column + 7, row + 2, after[0])
    tile.put(column + 7, row + 3, "``", -1, 1)
    tile.wire(column + 5, row + 4, after[1:], one)


def walked(found: Machine, order: Sequence[int], n: int) -> str:
    """Return the tile walking ``found`` from the last of ``order`` to the first."""
    states = len(found.answers)
    tile = _Tile(found)
    reads = _reads(order, n)
    # Row 0 up to the turn, then row 3 back to the lanes.
    lanes = 2 * states + 2
    width = max(lanes + _SIDE - 2, (len(reads) + lanes + 10) // 2 + 1)
    turn = width - 4
    tile.put(0, 0, "'" + "`" + reads[: turn - 2])
    tile.put(turn, 0, "``", 1, 1)
    tile.put(turn + 1, 2, "``", -1, 1)
    tile.wire(turn - 1, 3, reads[turn - 2 :], found.start)
    tile.put(0, tile.height - 1, "`")
    tile.put(width - 2, tile.height - 1, "1")
    tile.put(1, 0, "`" * tile.height, 0, 1)
    tile.put(width - 1, 0, "0" * tile.height, 0, 1)
    for state in range(states):
        _block(tile, found, state, width - 9)
    tile.join()
    return "\n".join(
        "".join(tile.cells.get((x, y), " ") for x in range(width))
        for y in range(tile.height)
    )
