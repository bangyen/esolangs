"""The default dialect's lookup, with the table left on the program grid.

A swap hands the beam to the second grid, whose ``|`` cells then move the
program grid's own marker over the table.  Stages write that second program:
one ``|`` for each row the marker climbs, and a runway entered one cell
further along for each column.  An entry costs its one cell; none is copied.

Folded over the first input, a cell holds both its answers: ``0``, ``1``,
blank for the input itself, copied in from the second grid, or ``N`` for its
complement.  A compare sends the beam north off an ``N`` cell, and the next
``N`` above sends it back, so a chain of compares, one for each ``N`` a column
can hold, lets it leave the table's top and print.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import lru_cache
from typing import NamedTuple

from esolangs.generation.projection import WeightedLookup
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.b_tapemark.builder import NARROW_STAGE, Builder

#: A straight run of cells: first column and row, step, length.
type _Leg = tuple[int, int, int, int, int]

#: A block of the stack: its rows, and its drawing at a corner.  The beam
#: enters and leaves every block on its west column, heading south.
type _Block = tuple[int, Callable[[Builder, int, int], None]]

#: Rows above the table that merge the ``N`` exits and print the complement.
_EXIT_ROWS = 7

#: A cell by its answers for a first input of 0 and of 1.
_PAIRS = {"00": "0", "11": "1", "01": " ", "10": "N"}

#: Writes ``+!``, where the climb ends.
_START = ("     /!*<", "     |", "/||+*/")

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

#: Most side-by-side columns the stack is cut into.
_COLUMNS = 4


class Shape(NamedTuple):
    """A layout: its box, the table's row bits, its chain and the stack's cuts."""

    width: int
    height: int
    row_bits: int
    chain: int | None
    cuts: tuple[int, ...]


def _reach(lengths: Sequence[int], done: int) -> int:
    """Return how far into repeated ``|*x`` legs of ``lengths`` get.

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


def _write(b: Builder, legs: Sequence[_Leg], char: str, done: int, end: int) -> None:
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
        _write(b, legs, "N", 0, end)
        _snake(b, x, y, y + rows, (0, 2, 4, 6))
        b.put(x + 8, y + rows, "\\")
        b.row(x, y + rows + 1, "/     ||/")

    return rows + 2, draw


def _climb_stage(weight: int) -> _Block:
    """Read a row input; a 0 writes ``weight`` pipes two columns east of the pointer.

    Both sides leave the pointer on its column, below all they wrote.
    """

    def lengths(grow: int) -> list[int]:
        return [2 + grow] if grow < 3 else [2, grow - 2, grow - 3, grow - 3, grow - 2]

    # The first pipe needs no step before it.
    end = 3 * weight
    grow = max(0, -(-(end - 1 - 2) // 4))
    while _reach(lengths(grow), 1) < end:
        grow += 1

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(NARROW_STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.row(x + 6, y + 1, "| \\")
        b.row(x + 6, y + 4 + grow, "| /")
        b.put(x + 1, y + 5 + grow, "|")
        top, bottom = y + 4, y + 3 + grow
        starts = [(8, y + 2)]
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
        _write(b, legs, "|", 1, end)

    return len(NARROW_STAGE) + grow, draw


def _runway(columns: int) -> _Block:
    """Turn the climb's foot west, along a pipe for each column and one more."""
    end = 3 * (columns + 1)
    # The first run of seven fills; each later one opens on a copy and wastes a cell.
    legs = 1 - (-max(0, end - 7) // 6)

    def draw(b: Builder, x: int, y: int) -> None:
        b.row(x, y, "\\||*/   \\")
        for leg in range(legs):
            row = y + 1 + 2 * leg
            b.put(x + 8, row, "/")
            b.put(x, row, "/")
            if leg + 1 < legs:
                b.put(x, row + 1, "\\")
                b.put(x + 8, row + 1, "\\")
        runs = [(x + 7, y + 1 + 2 * leg, -1, 0, 7) for leg in range(legs)]
        _write(b, runs, "|", 0, end)
        b.put(x, y + 2 * legs, "|")

    return 2 * legs + 1, draw


def _walk_stage(weight: int) -> _Block:
    """Read a column input; a 0 walks the pointer ``weight`` east.

    Past two steps, which fit the stage's own rows, each pair of rows walks six.
    """
    grow = 2 * (-(-max(0, weight - 2) // 6))

    def draw(b: Builder, x: int, y: int) -> None:
        for at, line in enumerate(NARROW_STAGE):
            b.row(x, y + at + (grow if at >= 4 else 0), line)
        b.put(x + 8, y + 1, "\\")
        b.put(x + 8, y + 4 + grow, "/")
        b.put(x + 1, y + 5 + grow, "|")
        for at in range(min(weight, 2)):
            b.put(x + 7 - at, y + 1, "|")
        for done in range(2, weight, 6):
            row = y + 4 + (done - 2) // 3
            b.put(x + 8, row, "/")
            b.put(x, row, "/")
            b.put(x, row + 1, "\\")
            b.put(x + 8, row + 1, "\\")
            b.row(x + 1, row + 1, "|" * min(6, weight - done))

    return len(NARROW_STAGE) + grow, draw


def _stack(
    weights: Sequence[int], columns: int, chain: int | None
) -> tuple[list[_Block], int]:
    """Return the blocks down the stack, and the rows to climb to the runway."""
    ignored = _picture(("-", "|"))
    if chain is None:
        blocks = [_picture(_START)]
    else:
        blocks = [_picture(_PAIRED_START), _chain(chain)]
        weights = weights[1:]
    rows = max(i for i, weight in enumerate(weights) if weight >= columns) + 1
    blocks += [_climb_stage(w // columns) if w else ignored for w in weights[:rows]]
    blocks.append(_runway(columns))
    blocks += [_walk_stage(w) if w else ignored for w in weights[rows:]]
    return blocks, sum(2 if w else 1 for w in weights[rows:])


def _cut(heights: Sequence[int], columns: int) -> tuple[int, tuple[int, ...]]:
    """Cut the stack into ``columns`` of least height: that height, and the cuts.

    Every column but the last ends on a row leading to the next one's top row.
    """
    total = [0]
    for height in heights:
        total.append(total[-1] + height)
    count = len(heights)
    best: list[tuple[int, tuple[int, ...]]]
    best = [(total[end] + 1, ()) for end in range(count)]
    best.append((total[count], ()))
    for _ in range(columns - 1):
        step: list[tuple[int, tuple[int, ...]]] = []
        for end in range(count + 1):
            last = int(end < count)
            step.append(
                min(
                    (
                        (max(high, 1 + total[end] - total[cut] + last), (*cuts, cut))
                        for cut, (high, cuts) in enumerate(best[:end])
                        if cut
                    ),
                    default=(total[count] + 1 << 8, ()),
                )
            )
        best = step
    return best[count]


@lru_cache(maxsize=256)
def shapes(weights: tuple[int, ...], chains: tuple[int, ...]) -> tuple[Shape, ...]:
    """Return every layout's box, undrawn.

    ``chains`` holds the folded table's chain at each number of row bits, from
    none; it is empty where the table stays whole.
    """
    found = []
    inputs = sum(weight > 0 for weight in weights)
    plain = [(inputs, a, None) for a in range(1, inputs + 1)]
    # The complement's printout is four columns wide.
    folded = [(inputs - 1, a, chains[a]) for a in range(1, len(chains) - 2)]
    for bits, a, chain in plain + folded:
        columns = 1 << (bits - a)
        blocks, climb = _stack(weights, columns, chain)
        heights = [height for height, _ in blocks]
        # The climb turns on the last block's last row and under its three runs.
        heights[-1] += 1 - (-climb // 3)
        table = (1 << a) + (_EXIT_ROWS if chain else 0)
        for count in range(1, min(_COLUMNS, len(heights)) + 1):
            height, cuts = _cut(heights, count)
            width = 10 * count - 1 + columns + bool(chain)
            found.append(Shape(width, max(height, table), a, chain, cuts))
    return tuple(found)


def _fold(table: str) -> tuple[str, tuple[int, ...]]:
    """Return the table's halves as cells, and the chain at each number of row bits."""
    half = len(table) // 2
    cells = "".join(
        _PAIRS[low + high] for low, high in zip(table[:half], table[half:], strict=True)
    )
    counts = [int(cell == "N") for cell in cells]
    chains = [max(counts)]
    while len(counts) > 1:
        middle = len(counts) // 2
        counts = [a + b for a, b in zip(counts[:middle], counts[middle:], strict=True)]
        chains.append(max(counts))
    return cells, tuple(chains)


def _draw(weights: tuple[int, ...], cells: str, shape: Shape) -> str:
    rows = 1 << shape.row_bits
    columns = len(cells) // rows
    blocks, climb = _stack(weights, columns, shape.chain)
    b = Builder()
    x = y = 0
    bottom = shape.height - 1
    for index, (height, draw) in enumerate(blocks):
        if index in shape.cuts:
            b.put(x, bottom, "\\")
            b.put(x + 9, bottom, "/")
            b.put(x + 9, 0, "/")
            b.put(x + 10, 0, "\\")
            x, y = x + 10, 1
        draw(b, x, y)
        y += height
    # Up three columns to the runway, then out to the swap beside the table.
    y -= 1
    del b.cells[x, y]
    _snake(b, x, y, bottom, (0, 2, 4, 6))
    b.put(x + 8, bottom, "%")
    ups = [(col, row) for col in (1, 3, 5) for row in range(bottom - 1, y, -1)]
    for col, row in ups[:climb]:
        b.put(x + col, row, "|")
    x += 9
    top = bottom + 1 - rows
    for row in range(rows):
        b.row(x, top + row, cells[row * columns : (row + 1) * columns])
    if shape.chain:
        _exits(b, x, top - 1, columns)
    return b.render()


def _exits(b: Builder, x: int, y: int, columns: int) -> None:
    """Merge the beams leaving ``columns`` north and print the complement.

    Odd columns turn east on the lower row and even ones two rows up; each
    ``*`` skips the next turn, so a beam only meets its own.
    """
    for col in range(columns):
        b.put(x + col, y, "*/"[col % 2])
        if col + 1 < columns:
            b.put(x + col, y - 2, "/*"[col % 2])
    east = x + columns
    b.put(east, y, "/")
    b.put(east, y - 1, "*")
    b.put(east, y - 2, "/")
    b.row(east - 3, y - 3, "\\||\\")
    b.put(east - 3, y - 4, "?")
    b.put(east - 3, y - 5, "1")
    b.row(east - 3, y - 6, "/0!")


def in_place(lookup: WeightedLookup, *, balance: bool = False) -> str:
    """Return the layout of least area, or of least side."""
    weights, table = tuple(lookup.weights), lookup.table
    cells = table
    chains: tuple[int, ...] = ()
    # The folded input is read at a known spot, so it must be the first one;
    # its half needs a row and two column inputs.
    if 2 * weights[0] == len(table) >= 16:
        cells, chains = _fold(table)

    def cost(shape: Shape) -> tuple[int, int]:
        width, height = shape.width, shape.height
        return rendered_side(width, height) if balance else 0, width * height

    best = min(shapes(weights, chains), key=cost)
    return _draw(weights, table if best.chain is None else cells, best)
