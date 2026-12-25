"""The lookup, with the table left on the program grid.

A swap hands the beam to the second grid, whose ``|`` cells then move the
program grid's own marker over the table.  Stages write that second program:
one ``|`` for each row the marker climbs, and a runway entered one cell
further along for each column.  An entry costs its one cell; none is copied.

Under ``old`` the grid that swaps takes the step.  A 0 then comes back a row
below its compare with the pointer two columns further east, so a climb writes
a column further along and a walk of ``weight`` owes two steps less.  The last
swap leaves the marker a column further east, where the table starts.  ``old``
below is that offset, 1 or 0.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from esolangs.generation.projection import WeightedLookup
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.b_tapemark.builder import STAGE, Builder

#: A straight run of cells: first column and row, step, length.
type _Leg = tuple[int, int, int, int, int]

#: A block of the stack: its rows, and its drawing at a corner.  The beam
#: enters and leaves every block on its west column, heading south.
type _Block = tuple[int, Callable[[Builder, int, int], None]]

#: Writes ``+!``, where the climb ends, two or under ``old`` three columns east.
_START = (
    ("     /!*<", "     |", "/||+*/"),
    ("      /!*<", "      |", "/|||+*/"),
)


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


def _write(b: Builder, legs: Sequence[_Leg], done: int, end: int) -> None:
    """Place cells ``done`` to ``end`` of repeated ``|*|`` along ``legs``."""
    for x, y, dx, dy, length in legs:
        at = 0
        while at < length and done < end and not (done % 3 == 1 and at + 1 == length):
            b.put(x + dx * at, y + dy * at, "|*|"[done % 3])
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


def _stack(weights: Sequence[int], columns: int, old: int) -> tuple[list[_Block], int]:
    """Return the blocks down the stack, and the rows to climb to the runway."""
    ignored = _picture(("-", "|"))
    rows = max(i for i, weight in enumerate(weights) if weight >= columns) + 1
    blocks = [_picture(_START[old])]
    blocks += [
        _climb_stage(w // columns, old) if w else ignored for w in weights[:rows]
    ]
    blocks.append(_runway(columns, old))
    blocks += [_walk_stage(w, old) if w else ignored for w in weights[rows:]]
    return blocks, sum(2 if w else 1 for w in weights[rows:])


def _size(weights: Sequence[int], columns: int, rows: int, old: int) -> tuple[int, int]:
    """Return the width and height of the box with ``columns`` of the table."""
    blocks, climb = _stack(weights, columns, old)
    # The climb turns on the last block's last row and under its three runs.
    height = sum(height for height, _ in blocks) + 1 - (-climb // 3)
    return 9 + old + columns, max(height, rows)


def _draw(weights: Sequence[int], table: str, columns: int, old: int) -> str:
    """Draw the stack beside ``table`` cut into rows of ``columns``."""
    rows = len(table) // columns
    blocks, climb = _stack(weights, columns, old)
    bottom = _size(weights, columns, rows, old)[1] - 1
    b = Builder()
    y = -1
    for height, place in blocks:
        place(b, 0, y + 1)
        y += height
    # Up three columns to the runway, then out to the swap beside the table.
    del b.cells[0, y]
    _snake(b, 0, y, bottom, (0, 2, 4, 6))
    b.put(8, bottom, "%")
    ups = [(col, row) for col in (1, 3, 5) for row in range(bottom - 1, y, -1)]
    for col, row in ups[:climb]:
        b.put(col, row, "|")
    for row in range(rows):
        entries = table[row * columns : (row + 1) * columns]
        b.row(9 + old, bottom + 1 - rows + row, entries)
    return b.render()


def in_place(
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

    def cost(columns: int) -> tuple[int, int]:
        wide, high = _size(weights, columns, len(table) // columns, old)
        return rendered_side(wide, high) if balance else 0, wide * high

    # The marker climbs to a row, so an input picks between two at least.
    sizes = [1 << bits for bits in range(sum(map(bool, weights)))]
    if width is not None:
        sizes = [size for size in sizes if size <= max(1, width - 9 - old)]
    return _draw(weights, table, min(sizes, key=cost), old)
