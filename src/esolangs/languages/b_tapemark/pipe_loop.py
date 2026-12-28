r"""The lookup whose stages leave one pipe a row: a loop writes the climb.

In :mod:`.in_place` a row stage's 0 writes its climb, ``|*|``, three cells a
pipe.  Here it only moves the second grid's pointer south, a plain ``|`` a row.
Then one fixed loop, north, ``%`` checks, west, ``*|`` writes, east, walks the
pointer back up to a stopper the start wrote and leaves a pipe in each row it
passes.  Its exit swaps to the second grid, whose beam crosses blank cells to
a ``%`` the runway wrote and swaps back with the pointer at the walk's start.

The walks run west and the table stands west of the last ``%``; a start of
four rows uses the free column above the table, else one of six.  The loop
costs a row of the table a few steps, so a row's steps grow with the rows,
not their square root.  The default dialect alone.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.wrap import balance_score
from esolangs.languages.b_tapemark.builder import STAGE, Builder
from esolangs.languages.b_tapemark.in_place import _snake

#: A block of the stack: its rows, and its drawing at a corner.  The beam
#: enters and leaves every block on its west column, heading south.
type _Block = tuple[int, Callable[[Builder, int, int], None]]

#: A mirror's turn of a heading, east, south, west, north as 0 to 3.
_TURN = {
    ("/", 0): 3,
    ("/", 1): 2,
    ("/", 2): 1,
    ("/", 3): 0,
    ("\\", 0): 1,
    ("\\", 1): 0,
    ("\\", 2): 3,
    ("\\", 3): 2,
}
_STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))
#: The cells of a runway's run, a turn at each end.
_RUN = 7


def _lay(b: Builder, x: int, y: int, heading: int, path: str) -> tuple[int, int, int]:
    """Place ``path`` along a beam from ``(x, y)``, the mirrors turning it.

    A ``*`` places its copied cell and skips it; a blank is passed.  Return
    where the beam goes next, and its heading.
    """
    at = 0
    while at < len(path):
        char = path[at]
        if char != " ":
            b.put(x, y, char)
        if char in "/\\":
            heading = _TURN[char, heading]
        dx, dy = _STEP[heading]
        x, y = x + dx, y + dy
        if char == "*":
            b.put(x, y, path[at + 1])
            x, y = x + dx, y + dy
            at += 1
        at += 1
    return x, y, heading


def _start() -> _Block:
    """Write ``!`` and ``+`` down the climb's column, the stopper beside the ``+``."""

    def draw(b: Builder, x: int, y: int) -> None:
        b.put(x + 3, y, "<")
        _lay(b, x + 2, y, 2, "*!/|*+\\|*!/|*//|*\\\\|   /||||   /")

    return 6, draw


def _start_west() -> _Block:
    """The same in four rows, with the column west of the stack."""

    def draw(b: Builder, x: int, y: int) -> None:
        b.put(x - 1, y, ">")
        _lay(b, x, y, 0, "*!|*/|*\\\\|/|*!|*+||/\\\\")

    return 4, draw


def _row_stage(weight: int) -> _Block:
    """Read a row input; a 0 moves the pointer ``weight`` rows south."""
    grow = 0
    # The legs' cells: one column, or past three rows five.
    while (2 + grow if grow < 3 else 4 * grow - 8) < weight:
        grow += 1

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.put(x + 8, y + 1, "\\")
        b.put(x + 8, y + 4 + grow, "/")
        b.put(x + 1, y + 5 + grow, "|")
        top, bottom = y + 4, y + 3 + grow
        starts = [(8, y + 2)]
        lengths = [2 + grow]
        if grow >= 3:
            b.put(x + 8, top, "/")
            b.put(x, top, "/")
            _snake(b, x, top + 1, bottom, (0, 2, 4))
            b.put(x + 5, bottom, "/")
            b.put(x + 5, top + 1, "/")
            b.put(x + 8, top + 1, "\\")
            starts += [(0, top + 1), (2, top + 2), (4, top + 2), (8, top + 2)]
            lengths = [2, grow - 2, grow - 3, grow - 3, grow - 2]
        cells = [
            (x + col, row + at)
            for (col, row), length in zip(starts, lengths, strict=True)
            for at in range(length)
        ]
        for cell in cells[:weight]:
            b.put(*cell, "|")

    return len(STAGE) + grow, draw


def _ignored() -> _Block:
    def draw(b: Builder, x: int, y: int) -> None:
        b.put(x, y, "-")
        b.put(x, y + 1, "|")

    return 2, draw


def _runs(chunks: Sequence[str]) -> list[str]:
    """Pack ``chunks`` into runs of seven cells, none split, blanks after."""
    runs, run = [], ""
    for chunk in chunks:
        if len(run) + len(chunk) > _RUN:
            runs.append(run.ljust(_RUN))
            run = ""
        run += chunk
    return [*runs, run.ljust(_RUN)]


def _runway(columns: int) -> _Block:
    r"""Write the runway east, the exit's ``%`` west, and run the loop.

    East: the climb's foot, a pipe a column and one more.  West: the ``%`` the
    exit swaps back on, a ``\`` that turns it, and the pointer to the loop's
    column.  The last run west is the loop's top row.
    """
    east = _runs(["|", "|", "*\\", "|", "|", "|", "*|"] + ["|*|"] * columns)
    west = _runs(["*%"] + ["|"] * (columns + 1) + ["*\\"])
    path = "\\" + "/       /\\".join(run + "\\" for run in east) + "|/"
    path += "".join(run + "/\\       \\/" for run in west)
    path += "| *\\"
    top = 2 * len(east) + 2 * len(west)

    def draw(b: Builder, x: int, y: int) -> None:
        end = _lay(b, x, y, 1, path)
        if end != (x + 3, y + top, 2):
            raise AssertionError("the runway's path ends off the loop")
        for at, row in enumerate(("/|*|\\", "    %", "    |", "\\ | /")):
            b.row(x, y + top + at, row)
        b.put(x + 6, y + top + 1, "\\")
        b.put(x + 6, y + top + 2, "|")
        b.put(x + 6, y + top + 4, "/")
        b.put(x, y + top + 4, "/")

    return top + 5, draw


def _walk_stage(weight: int) -> _Block:
    """Read a column input; a 0 walks the pointer ``weight`` west."""
    grow = 2 * (-(-max(0, weight - 2) // 6))

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.put(x + 8, y + 1, "\\")
        b.put(x + 8, y + 4 + grow, "/")
        b.put(x + 1, y + 5 + grow, "|")
        for at in range(min(weight, 2)):
            b.put(x + 6 - at, y + 4 + grow, "|")
        for done in range(2, weight, 6):
            row = y + 4 + (done - 2) // 3
            b.put(x + 8, row, "/")
            b.put(x, row, "/")
            b.put(x, row + 1, "\\")
            b.put(x + 8, row + 1, "\\")
            b.row(x + 1, row, "|" * min(6, weight - done))

    return len(STAGE) + grow, draw


def _stack(
    weights: Sequence[int], columns: int, cut: int | None, *, west: bool
) -> tuple[list[_Block], list[int], list[int], int]:
    """Return the blocks, their climbs and walks, and the rows the climb starts at."""
    rows_in = max(i for i, weight in enumerate(weights) if weight >= columns) + 1
    climbs = [weight // columns for weight in weights[:rows_in]]
    walks = list(weights[rows_in:])
    blocks = [_start_west() if west and cut is None else _start()]
    blocks += [_row_stage(w) if w else _ignored() for w in climbs]
    blocks.append(_runway(columns))
    blocks += [_walk_stage(w) if w else _ignored() for w in walks]
    return blocks, climbs, walks, sum(2 if w else 1 for w in climbs)


def _bottom(heights: Sequence[int], walks: Sequence[int], cut: int | None) -> int:
    """Return the table's last row: four lanes up from the last block's last row."""
    last = sum(heights[cut or 0 :]) - (0 if cut is None else -1) - 1
    ups = 1 + sum(2 if w else 1 for w in walks)
    bottom = last + 2 - (-ups // 4)
    return bottom if cut is None else max(sum(heights[:cut]), bottom)


def _box(
    weights: Sequence[int], columns: int, cut: int | None, *, west: bool
) -> tuple[int, int]:
    """Return a width and height the layout is at least, without drawing it."""
    blocks, climbs, walks, _ = _stack(weights, columns, cut, west=west)
    bottom = _bottom([height for height, _ in blocks], walks, cut)
    # The table west of the stack's nine columns; cut, the start's ``<`` 13 east.
    return columns + (9 if cut is None else 14), max(bottom + 1, sum(climbs) + 1)


def _layout(
    table: str, weights: Sequence[int], columns: int, cut: int | None, *, west: bool
) -> str:
    """Draw the stack for ``weights``, cut before block ``cut`` if any."""
    n = len(weights)
    blocks, climbs, walks, base = _stack(weights, columns, cut, west=west)
    rows_in = len(climbs)
    # The last block's south move goes.
    ups = 1 + sum(2 if w else 1 for w in walks)
    heights = [height for height, _ in blocks]
    b = Builder()
    xs, ys, y = [], [], 0
    for index, height in enumerate(heights):
        if index == cut:
            y = 1
        xs.append(10 if cut is not None and index < cut else 0)
        ys.append(y)
        y += height
    x, last = 0, y - 1
    bottom = _bottom(heights, walks, cut)
    if cut is not None:
        first = sum(heights[:cut])
        b.put(10, first, "/")
        b.put(9, first, "\\")
        b.put(9, 0, "\\")
        b.put(0, 0, "/")
    for (_, draw), bx, by in zip(blocks, xs, ys, strict=True):
        draw(b, bx, by)
    del b.cells[x, last]
    # Down column 0, up 1, down 2, ... up 7, down 8, then west to the %.
    lanes = []
    for col in (0, 2, 4, 6):
        b.put(x + col, bottom - 1, "\\")
        b.put(x + col + 1, bottom - 1, "/")
        b.put(x + col + 1, last, "/")
        b.put(x + col + 2, last, "\\")
        lanes += [(x + col + 1, row) for row in range(bottom - 2, last, -1)]
    b.put(x + 8, bottom, "/")
    if len(lanes) < ups:
        raise AssertionError("the lanes up are too short")
    for cell in lanes[:ups]:
        b.put(*cell, "|")
    b.put(x, bottom, "%")
    cells: dict[tuple[int, int], str] = {}
    for row in range(1 << n):
        zeros = [bit == "0" for bit in format(row, f"0{n}b")]
        climb = sum(w for w, zero in zip(climbs, zeros[:rows_in], strict=True) if zero)
        walk = sum(w for w, zero in zip(walks, zeros[rows_in:], strict=True) if zero)
        key = (x - (columns - walk), bottom - (base - 1) - climb)
        if cells.setdefault(key, table[row]) != table[row]:
            raise AssertionError("two rows share a table cell")
    for col in range(columns):
        for row in range(sum(climbs) + 1):
            key = (x - columns + col, bottom - (base - 1) - row)
            b.put(*key, cells.get(key, "0"))
    return b.render()


def pipe_loops(
    table: str,
    n: int,
    width: int | None = None,
    *,
    balance: bool = False,
    beats: Callable[[int, int], bool] = lambda *_: True,
) -> list[str]:
    """Return the least layout of every reading, by area or balance, if any.

    Each tries every power of two of columns that leaves a row input and a
    column input, uncut and cut before every block.  Only layouts that fit
    ``width`` are drawn, and of those only where a box of the least they can
    be ``beats`` what the caller has: no larger layout is drawn.
    """
    found = []
    for used in readings(table, n):
        weights = input_weights(table, n, essential=used).weights
        layouts = []
        for bits in range(1, n):
            columns = 1 << bits
            if not any(w >= columns for w in weights):
                continue
            if not any(0 < w < columns for w in weights):
                continue
            for cut in (None, *range(2, len(weights) + 2)):
                box = _box(weights, columns, cut, west=cut is None)
                if (width is not None and box[0] > width) or not beats(*box):
                    continue
                try:
                    layout = _layout(table, weights, columns, cut, west=cut is None)
                except AssertionError:
                    if cut is not None:
                        raise
                    # The four-row start meets the table; the six-row is no shorter.
                    layout = _layout(table, weights, columns, None, west=False)
                if width is None or grid_width(layout) <= width:
                    layouts.append(layout)
        if layouts:
            found.append(min(layouts, key=balance_score if balance else grid_area))
    return found
