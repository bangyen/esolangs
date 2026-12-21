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

Folded over the first two, a cell is a digit, blank or one of 13 letters, each
with its own chain.  The way back from a chain passes a pipe for each chain
above it and one for each step of the two inputs, so the marker ends on the
answer in a small table, a row for each letter.
"""

from __future__ import annotations

from collections import Counter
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

#: Rows above the table that merge the exits, and that print the complement.
_MERGE_ROWS = 4
_EXIT_ROWS = 7

#: The letters of a table folded twice.
_LETTERS = "ABCDEFGHIJKLM"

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

#: Writes ``!+`` and a runway of three spaced pipes, then steps back to its start
#: and four up: the first two inputs' stages walk down onto it.
_QUAD_START = (
    ">*!|*+||\\",
    "/       /",
    "\\*|||*||\\",
    "/       /",
    "\\|*|    \\",
    "/ \\",
    "  |",
    "  |",
    "  |",
    "  |",
    "  \\|||||/",
)

#: Turns the way back onto the runway, and ends the column of chains beside it
#: in ``?+!``: a blank leaves like a letter, a digit is printed.
_QUAD_HEAD = (
    "*",
    "\\",
    "|",
    "\\|*!\\",
    "    |",
    "    *",
    " /\\ +",
    " || |",
    " |* *",
    "//| ?",
    "  \\|/",
)

#: Most side-by-side columns the stack is cut into.
_COLUMNS = 4


class Shape(NamedTuple):
    """A layout: its box, its table's row bits, folds and chains, its stack's cuts."""

    width: int
    height: int
    row_bits: int
    folds: int
    chains: tuple[int, ...]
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


def _letter(letter: str, count: int, *, last: bool) -> _Block:
    """Pipe the way back, then write ``count`` compares in the column beside it."""
    end = 3 * count + 1

    def lengths(rows: int) -> list[int]:
        return [max(0, rows - 5), rows - 2, rows - 2, rows - 1]

    rows = max(5, -(-3 * count // 4))
    while _reach(lengths(rows), 1) < end:
        rows += 1

    def draw(b: Builder, x: int, y: int) -> None:
        b.row(x, y, "*")
        b.row(x, y + 1, "|")
        b.row(x, y + 2, "|")
        b.row(x, y + 3, "\\|\\")
        _snake(b, x, y, y + rows - 1, (2, 4, 6, 8))
        starts = [(2, y + 4), (4, y + 1), (6, y + 1), (8, y + 1)]
        legs = [
            (x + col, row, 0, 1, length)
            for (col, row), length in zip(starts, lengths(rows), strict=True)
        ]
        _write(b, legs, letter, 1, end)
        # The last run goes on to the bottom row and turns west.
        del b.cells[x + 8, y + rows - 1]
        b.row(x, y + rows, "/     " + ("||" if last else " |") + "/")

    return rows + 1, draw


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
    weights: Sequence[int], columns: int, folds: int, chains: Sequence[int]
) -> tuple[list[_Block], int]:
    """Return the blocks down the stack, and the rows to climb to the runway."""
    ignored = _picture(("-", "|"))
    if folds == 0:
        blocks = [_picture(_START)]
    elif folds == 1:
        blocks = [_picture(_PAIRED_START), _chain(chains[0])]
    else:
        blocks = [_picture(_QUAD_START), _walk_stage(4), _walk_stage(2)]
        blocks.append(_picture(_QUAD_HEAD))
        blocks += [
            _letter(_LETTERS[at], count, last=at + 1 == len(chains))
            for at, count in enumerate(chains)
        ]
    weights = weights[folds:]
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
def shapes(
    weights: tuple[int, ...], *folded: tuple[tuple[int, ...], ...]
) -> tuple[Shape, ...]:
    """Return every layout's box, undrawn.

    ``folded`` holds the chains at each number of row bits, from none, of the
    table folded once, then twice.
    """
    found = []
    inputs = sum(weight > 0 for weight in weights)
    plain = [(inputs, a, 0, ()) for a in range(1, inputs + 1)]
    # The complement's printout is four columns wide, the answers' table six.
    folds = [
        (inputs - fold, a, fold, chains[a])
        for fold, chains in enumerate(folded, 1)
        for a in range(1, len(chains) - 1 - fold)
        if fold == 1 or chains[a]
    ]
    for bits, a, fold, chain in plain + folds:
        columns = 1 << (bits - a)
        blocks, climb = _stack(weights, columns, fold, chain)
        heights = [height for height, _ in blocks]
        # The climb turns on the last block's last row and under its three runs.
        heights[-1] += 1 - (-climb // 3)
        leaves = any(chain)
        above = _EXIT_ROWS if fold == 1 else _MERGE_ROWS + 2 + len(chain)
        table = (1 << a) + (above if leaves else 0)
        for count in range(1, min(_COLUMNS, len(heights)) + 1):
            height, cuts = _cut(heights, count)
            width = 10 * count - 1 + columns + leaves
            found.append(Shape(width, max(height, table), a, fold, chain, cuts))
    return tuple(found)


def _chains(cells: str, letters: str) -> tuple[tuple[int, ...], ...]:
    """Return the most of each letter in a column, at each number of row bits."""
    found = []
    for letter in letters:
        counts = [int(cell == letter) for cell in cells]
        most = [max(counts)]
        while len(counts) > 1:
            middle = len(counts) // 2
            counts = [
                a + b for a, b in zip(counts[:middle], counts[middle:], strict=True)
            ]
            most.append(max(counts))
        found.append(most)
    return tuple(zip(*found, strict=True))


class Folded(NamedTuple):
    """A table folded over its first inputs: its cells, and each letter's answers."""

    cells: str
    answers: tuple[str, ...]
    chains: tuple[tuple[int, ...], ...]


def fold_once(table: str) -> Folded:
    """Return the table's halves as pairs."""
    half = len(table) // 2
    pairs = zip(table[:half], table[half:], strict=True)
    cells = "".join(_PAIRS[low + high] for low, high in pairs)
    return Folded(cells, (), _chains(cells, "N"))


def fold_twice(table: str) -> Folded:
    """Return the table's quarters as digits, letters and the commonest blank."""
    size = len(table) // 4
    quads = [
        "".join(quad)
        for quad in zip(
            *(table[at : at + size] for at in range(0, 4 * size, size)), strict=True
        )
    ]
    common = Counter(quads)
    mixed = sorted(set(common) - {"0000", "1111"}, key=lambda q: (-common[q], q))
    names = {"0000": "0", "1111": "1"}
    names.update(zip(mixed, " " + _LETTERS, strict=False))
    cells = "".join(map(names.__getitem__, quads))
    letters = _LETTERS[: len(mixed) - 1]
    chains = _chains(cells, letters) if letters else ((),)
    return Folded(cells, tuple(mixed), chains)


def draw(
    weights: tuple[int, ...], cells: str, shape: Shape, answers: Sequence[str] = ()
) -> str:
    """Draw ``shape`` over ``cells``, whose letters mean ``answers``."""
    rows = 1 << shape.row_bits
    columns = len(cells) // rows
    blocks, climb = _stack(weights, columns, shape.folds, shape.chains)
    b = Builder()
    x = y = 0
    bottom = shape.height - 1
    for index, (height, place) in enumerate(blocks):
        if index in shape.cuts:
            b.put(x, bottom, "\\")
            b.put(x + 9, bottom, "/")
            b.put(x + 9, 0, "/")
            b.put(x + 10, 0, "\\")
            x, y = x + 10, 1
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
    x += 9
    top = bottom + 1 - rows
    for row in range(rows):
        b.row(x, top + row, cells[row * columns : (row + 1) * columns])
    if any(shape.chains):
        east = x + columns
        _merge(b, x, top - 1, columns)
        if shape.folds == 1:
            b.row(east - 3, top - 4, "\\||\\")
            b.put(east - 3, top - 5, "?")
            b.put(east - 3, top - 6, "1")
            b.row(east - 3, top - 7, "/0!")
        else:
            b.row(east - 2, top - 4, "\\|\\")
            b.put(east - 2, top - 5, "?")
            for at, quad in enumerate(answers):
                b.row(east - 5, top - 6 - at, quad)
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


def in_place(lookup: WeightedLookup, *, balance: bool = False) -> str:
    """Return the layout of least area, or of least side."""
    weights, table = tuple(lookup.weights), lookup.table
    size = len(table)
    # A folded input is read at a known spot, so it must be among the first;
    # what is left needs a row input and two or three column inputs.
    folded = [Folded(table, (), ())]
    if 2 * weights[0] == size >= 16:
        folded.append(fold_once(table))
        # Under ten inputs the second fold's setup won 2 of 600 tables.
        if 4 * weights[1] == size >= 1024:
            folded.append(fold_twice(table))

    def cost(shape: Shape) -> tuple[int, int]:
        width, height = shape.width, shape.height
        return rendered_side(width, height) if balance else 0, width * height

    best = min(shapes(weights, *(fold.chains for fold in folded[1:])), key=cost)
    chosen = folded[best.folds]
    return draw(weights, chosen.cells, best, chosen.answers)
