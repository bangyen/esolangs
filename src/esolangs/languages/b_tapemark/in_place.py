"""The lookup, with the table left on the program grid.

A swap hands the beam to the second grid, whose ``|`` cells then move the
program grid's own marker over the table.  Stages write that second program:
one ``|`` for each row the marker climbs, and a runway entered one cell
further along for each column.  An entry costs its one cell; none is copied.
The stack stands in one column or, cut between two blocks, in two.

Folded over the first input, a cell holds both its answers: ``0``, ``1``,
blank for the input itself, copied in from the second grid, or ``N`` for its
complement.  A compare sends the beam north off an ``N`` cell, and the next
``N`` above sends it back, so a chain of compares, one for each ``N`` a column
can hold, lets it leave the table's top and print.  Only the default dialect
folds.

Under ``old`` the grid that swaps takes the step.  A 0 then comes back a row
below its compare with the pointer two columns further east, so a climb writes
a column further along and a walk of ``weight`` owes two steps less.  The last
swap leaves the marker a column further east, where the table starts.  ``old``
below is that offset, 1 or 0.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from itertools import accumulate
from typing import NamedTuple

from esolangs.generation.projection import WeightedLookup
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.b_tapemark.builder import STAGE, Builder

#: A straight run of cells: first column and row, step, length.
type _Leg = tuple[int, int, int, int, int]

#: A block of the stack: its rows, and its drawing at a corner.  The beam
#: enters and leaves every block on its west column, heading south.
type _Block = tuple[int, Callable[[Builder, int, int], None]]

#: Most columns the stack is cut into, one or two.
_COLUMNS = 2
#: Rows above a folded table that merge the exits and print the complement.
_EXIT_ROWS = 7
#: A cell by its answers for a first input of 0 and of 1.
_PAIRS = {"00": "0", "11": "1", "01": " ", "10": "N"}

#: Writes ``+!``, where the climb ends, two or under ``old`` three columns east.
_START = (
    ("     /!*<", "     |", "/||+*/"),
    ("      /!*<", "      |", "/|||+*/"),
)

#: Reads the first input and writes both endings around it; the second grid
#: then holds, its chain of compares rising to the mirror::
#:
#:       !
#:       +
#:     !+x*\      x is the input, copied to a blank cell, then printed
#:       | N      a beam back from an N cell climbs the column of x:
#:         N      x = 1 swaps out to print 0, x = 0 prints the 1 it sees
_PAIRED_START = (
    " /      \\",
    " |      !",
    " | /|*\\\\*",
    " | *    |",
    " * *    +",
    " | |    *",
    " \\|/   *|",
    ">*!|*+|-/",
    "/      /",
)


class _Shape(NamedTuple):
    """A layout: its cells, folded or not, their columns, its cut and its box."""

    cells: str
    folded: bool
    columns: int
    cut: int
    width: int
    height: int


def _reach(lengths: Sequence[int], done: int) -> int:
    """Return how far into repeated ``|*|`` legs of ``lengths`` get.

    ``*`` skips the cell it copies, so no leg ends between the two.
    """
    for length in lengths:
        left = length
        if done % 3 == 1:
            if left < 2:
                continue
            done, left = done + 2, left - 2
        done += left // 3 * 3 + (left % 3 > 0)
    return done


def _write(
    b: Builder, legs: Sequence[_Leg], done: int, end: int, char: str = "|"
) -> None:
    """Place cells ``done`` to ``end`` of repeated ``|*char`` along ``legs``."""
    for x, y, dx, dy, length in legs:
        at = 0
        while at < length and done < end and not (done % 3 == 1 and at + 1 == length):
            b.put(x + dx * at, y + dy * at, ("|*" + char)[done % 3])
            at, done = at + 1, done + 1


def _snake(b: Builder, x: int, top: int, bottom: int, downs: Sequence[int]) -> None:
    """Turn a southbound beam up between the columns ``downs``, and off east."""
    for col in downs:
        b.put(x + col, bottom, "\\")
        if col != downs[-1]:
            b.put(x + col + 1, bottom, "/")
            b.put(x + col + 1, top, "/")
            b.put(x + col + 2, top, "\\")


def _picture(rows: Sequence[str]) -> _Block:
    def draw(b: Builder, x: int, y: int) -> None:
        for at, row in enumerate(rows):
            b.row(x, y + at, row)

    return len(rows), draw


def _chain(count: int) -> _Block:
    """Write ``count`` compares below the mirror, then step to the stages' column."""
    end = 3 * count + 1
    # Four runs south, the first a cell longer: its top only steps off the mirror.
    rows = max(1, -(-(end + 1) // 4))
    while _reach([rows - 1] * 4, 0) < end:
        rows += 1

    def draw(b: Builder, x: int, y: int) -> None:
        b.put(x, y, "|")
        legs = [(x + col, y + 1, 0, 1, rows - 1) for col in (0, 2, 4, 6)]
        _write(b, legs, 0, end, "N")
        _snake(b, x, y, y + rows, (0, 2, 4, 6))
        b.put(x + 8, y + rows, "\\")
        b.row(x, y + rows + 1, "/     ||/")

    return rows + 2, draw


def _climb_stage(weight: int, old: int) -> _Block:
    """Read a row input; a 0 writes ``weight`` pipes east of the pointer.

    Both sides leave the pointer on its column, below all they wrote.
    """

    def lengths(grow: int) -> list[int]:
        first = 2 - old
        if grow < 3:
            return [first + grow]
        return [first, grow - 2, grow - 3, grow - 3, grow - 2]

    # The first pipe needs no step before it.
    end = 3 * weight
    grow = max(0, -(-(end - 1 - 2) // 4))
    while _reach(lengths(grow), 1) < end:
        grow += 1

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.put(x + 8, y + 1 + old, "\\")
        b.put(*((x + 5, y + 4 + grow) if old else (x + 6, y + 1)), "|")
        b.row(x + 6, y + 4 + grow, "| /")
        b.put(x + 1, y + 5 + grow, "|")
        top, bottom = y + 4, y + 3 + grow
        starts = [(8, y + 2 + old)]
        if grow >= 3:
            # Column 7 carries the other side straight down.
            b.put(x + 8, top, "/")
            b.put(x, top, "/")
            _snake(b, x, top + 1, bottom, (0, 2, 4))
            b.put(x + 5, bottom, "/")
            b.put(x + 5, top + 1, "/")
            b.put(x + 8, top + 1, "\\")
            starts += [(0, top + 1), (2, top + 2), (4, top + 2), (8, top + 2)]
        legs = [
            (x + col, row, 0, 1, length)
            for (col, row), length in zip(starts, lengths(grow), strict=True)
        ]
        _write(b, legs, 1, end)

    return len(STAGE) + grow, draw


def _runway(columns: int, old: int) -> _Block:
    """Turn the climb's foot west, along a pipe for each column and one more.

    ``old`` runs the pipe the pointer stands on, so it needs no more.
    """
    end = 3 * (columns + 1 - old)
    # The first run of seven fills; each later one opens on a copy and wastes a cell.
    legs = 1 - (-max(0, end - 7) // 6)

    def draw(b: Builder, x: int, y: int) -> None:
        b.row(x, y, "\\|||*/  \\" if old else "\\||*/   \\")
        for leg in range(legs):
            row = y + 1 + 2 * leg
            b.put(x + 8, row, "/")
            b.put(x, row, "/")
            if leg + 1 < legs:
                b.put(x, row + 1, "\\")
                b.put(x + 8, row + 1, "\\")
        runs = [(x + 7, y + 1 + 2 * leg, -1, 0, 7) for leg in range(legs)]
        _write(b, runs, 0, end)
        b.put(x, y + 2 * legs, "|")

    return 2 * legs + 1, draw


def _walk_stage(weight: int, old: int) -> _Block:
    """Read a column input; a 0 walks the pointer ``weight`` east.

    Past two steps, which fit the stage's own rows, each pair of rows walks six.
    """
    grow = 2 * (-(-max(0, weight - 2) // 6))

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.put(x + 8, y + 1 + old, "\\")
        b.put(x + 8, y + 4 + grow, "/")
        b.put(x + 1, y + 5 + grow, "|")
        if old and weight == 1:
            b.put(x + 6, y + 4, "|")
        for at in range(0 if old else min(weight, 2)):
            b.put(x + 7 - at, y + 1, "|")
        for done in range(2, weight, 6):
            row = y + 4 + (done - 2) // 3
            b.put(x + 8, row, "/")
            b.put(x, row, "/")
            b.put(x, row + 1, "\\")
            b.put(x + 8, row + 1, "\\")
            b.row(x + 1, row + 1, "|" * min(6, weight - done))

    return len(STAGE) + grow, draw


def _stack(weights: Sequence[int], shape: _Shape, old: int) -> tuple[list[_Block], int]:
    """Return the blocks down the stack, and the rows to climb to the runway."""
    columns = shape.columns
    if shape.folded:
        weights = weights[1:]
        chain = max(shape.cells[at::columns].count("N") for at in range(columns))
        blocks = [_picture(_PAIRED_START), _chain(chain)]
    else:
        blocks = [_picture(_START[old])]
    ignored = _picture(("-", "|"))
    rows = max(i for i, weight in enumerate(weights) if weight >= columns) + 1
    blocks += [
        _climb_stage(w // columns, old) if w else ignored for w in weights[:rows]
    ]
    blocks.append(_runway(columns, old))
    blocks += [_walk_stage(w, old) if w else ignored for w in weights[rows:]]
    return blocks, sum(2 if w else 1 for w in weights[rows:])


def _shapes(weights: Sequence[int], cells: str, old: int) -> list[_Shape]:
    """Return every layout of ``cells``, folded if half the table, in its box."""
    # The marker climbs to a row, so an input picks between two at least, and
    # the complement's printout is four columns wide.
    inputs = len(cells).bit_length() - 1
    folded = inputs < sum(map(bool, weights))
    found = []
    for bits in range(2 * folded, inputs):
        shape = _Shape(cells, folded, 1 << bits, 0, 0, 0)
        blocks, climb = _stack(weights, shape, old)
        heights = [height for height, _ in blocks]
        # The climb turns on the last block's last row and under its three runs.
        total = sum(heights) + 1 - (-climb // 3)
        table = (len(cells) >> bits) + _EXIT_ROWS * folded
        wide = 9 + old + (1 << bits) + folded
        found.append(shape._replace(width=wide, height=max(total, table)))
        if _COLUMNS > 1:
            # Each column gives a row to the way over.
            high, cut = min(
                (1 + max(done, total - done), cut)
                for cut, done in enumerate(accumulate(heights[:-1]), 1)
            )
            wide += 10 + old
            found.append(shape._replace(cut=cut, width=wide, height=max(high, table)))
    return found


def _draw(weights: Sequence[int], shape: _Shape, old: int) -> str:
    """Draw the stack beside the table cut into rows of ``shape.columns``."""
    cells, columns = shape.cells, shape.columns
    rows = len(cells) // columns
    blocks, climb = _stack(weights, shape, old)
    bottom = shape.height - 1
    b = Builder()
    x = y = 0
    for index, (height, place) in enumerate(blocks):
        if index and index == shape.cut:
            b.put(x, bottom, "\\")
            x, y = 10 + old, 1
            b.put(x - 1, bottom, "/")
            b.row(x - 1, 0, "/\\")
        place(b, x, y)
        y += height
    # Up three columns to the runway, then out to the swap beside the table.
    y -= 1
    del b.cells[x, y]
    _snake(b, x, y, bottom, (0, 2, 4, 6))
    b.put(x + 8, bottom, "%")
    ups = [(col, row) for col in (1, 3, 5) for row in range(bottom - 1, y, -1)]
    for col, row in ups[:climb]:
        b.put(x + col, row, "|")
    x += 9 + old
    top = bottom + 1 - rows
    for row in range(rows):
        b.row(x, top + row, cells[row * columns : (row + 1) * columns])
    if shape.folded:
        _merge(b, x, top - 1, columns)
        for up, text in enumerate(("\\||\\", "?", "1", "/0!"), 4):
            b.row(x + columns - 3, top - up, text)
    return b.render()


def _merge(b: Builder, x: int, y: int, columns: int) -> None:
    """Bring the beams leaving ``columns`` north together, heading north beside them.

    Odd columns turn east on the lower row and even ones two rows up; each
    ``*`` skips the next turn, so a beam only meets its own.
    """
    for col in range(columns):
        b.put(x + col, y, "*/"[col % 2])
        if col + 1 < columns:
            b.put(x + col, y - 2, "/*"[col % 2])
    for row, char in zip((y, y - 1, y - 2), "/*/", strict=True):
        b.put(x + columns, row, char)


def _fold(weights: Sequence[int], table: str) -> str | None:
    """Return the table's halves as pairs, if its first input is the one it reads."""
    half = len(table) // 2
    # What is left needs a row input and two column inputs.
    if weights[0] != half or half < 8:
        return None
    pairs = zip(table[:half], table[half:], strict=True)
    return "".join(_PAIRS[low + high] for low, high in pairs)


def placed(
    lookup: WeightedLookup,
    width: int | None = None,
    *,
    balance: bool = False,
    old: bool = False,
) -> str:
    """Return the layout of least area, or of least side.

    With a ``width``, only layouts that fit it, or the narrowest: ten
    columns, eleven under ``old``.
    """
    weights, table = lookup.weights, lookup.table
    shapes = _shapes(weights, table, old)
    if not old and (folded := _fold(weights, table)):
        shapes += _shapes(weights, folded, old)
    if width is not None:
        shapes = [shape for shape in shapes if shape.width <= max(width, 10 + old)]

    def cost(shape: _Shape) -> tuple[int, int]:
        box = shape.width, shape.height
        return rendered_side(*box) if balance else 0, shape.width * shape.height

    return _draw(weights, min(shapes, key=cost), old)
