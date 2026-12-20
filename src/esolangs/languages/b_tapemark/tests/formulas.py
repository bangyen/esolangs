"""B-tapemark's cells, steps and written bits: the grid with stages beside it."""

from esolangs.generation.projection import WeightedLookup
from esolangs.languages.b_tapemark.generator import (
    _b_tapemark_beside,
    east_growth,
    grid_row_bits,
    grid_shape,
    south_growth,
)

_STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))
_MIRROR = {"\\": (1, 0, 3, 2), "/": (3, 2, 1, 0)}


def _cells(n: int, _: str) -> int:
    """Unary counted area, then the grid's over the essential counts m."""
    if n == 1:
        return 9 * 14
    shapes = (grid_shape(n, m, grid_row_bits(n, m)) for m in range(2, n + 1))
    return max(width * height for width, height in shapes)


def _steps_for(n: int, m: int) -> int:
    """Commands of the all-zero row when m of n inputs are essential.

    Row 0 is longest: a 0 side's walk is never shorter than the other
    side's fall.  The copy takes 2T + 9*rows/2 + cols and the walk under the
    grid 2*cols; each pair of rows a long east walk adds costs 16 more than
    falling through them, a snaked south walk 6 a row and 4.  The climb
    takes every row below the grid, then every second one.
    """
    a = grid_row_bits(n, m)
    rows, cols = 1 << a, 1 << (m - a)
    _, height = grid_shape(n, m, a)
    east = [cols, *(1 << k for k in range(m - a))]
    south = [1 << k for k in range(a - 1)]
    walks = sum(8 * east_growth(w) for w in east)
    walks += sum(6 * south_growth(w) + 4 for w in south if w > 4)
    below = height - 1 - rows
    climb = 2 * n + max(0, 2 * n - below)
    return (2 << m) + 9 * rows // 2 + 5 * cols + 28 * n + 8 + height + walks + climb


def _steps(n: int, _: str) -> int:
    """E: the longest all-zero row over the essential counts m.

    A symmetric table takes the counted narrow layout, whose longest row is
    50n + 24 commands (n + 1 answers, unit stages).
    """
    return max([50 * n + 24, *(_steps_for(n, m) for m in range(2, n + 1))])


def _bits(v: int) -> int:
    """Bits the snapshot counts for an int: its length (1 for 0), 1 more if negative."""
    return (v.bit_length() or 1) + (v < 0)


def _mark(x: int, y: int) -> int:
    """A cell of either grid: its character and its two coordinates."""
    return 8 + _bits(x) + _bits(y)


def _tail(
    cells: dict[tuple[int, int], str],
    at: tuple[int, int],
    pointer: tuple[int, int],
    digit: str,
) -> int:
    """Most bits of marks written and positions on the last stage's way out.

    The beam enters the stage at ``at`` heading down with the mark pointer
    at ``pointer``; ``digit`` is the input it reads.  The commands are the
    interpreter's: ``|`` steps the data pointer, ``*`` copies the cell it
    skips onto a blank data cell, ``-`` reads into one, a digit heading
    vertically swaps grids when the data cell equals it, ``%`` swaps on a
    mark, ``!`` halts.
    """
    grids = [cells, {}]
    where = [at, pointer]
    swapped, heading, written, peak = 0, 1, 0, 0
    pending = [digit]
    while (cmd := grids[swapped].get(where[swapped], " ")) != "!":
        other = 1 - swapped
        under = grids[other].get(where[other], " ")
        if cmd in _MIRROR:
            heading = _MIRROR[cmd][heading]
        elif cmd == "-" and under == " ":
            grids[other][where[other]] = pending.pop()
            written += _mark(*where[other])
        elif cmd == "*":
            x, y = where[swapped]
            where[swapped] = x + _STEP[heading][0], y + _STEP[heading][1]
            skipped = grids[swapped].get(where[swapped], " ")
            if under == " " and skipped != " ":
                grids[other][where[other]] = skipped
                written += _mark(*where[other])
        elif cmd == "|":
            x, y = where[other]
            where[other] = x + _STEP[heading][0], y + _STEP[heading][1]
        elif (cmd == "%" and under != " ") or (
            cmd.isdigit() and heading % 2 == 1 and under == cmd
        ):
            swapped = other
        x, y = where[swapped]
        where[swapped] = x + _STEP[heading][0], y + _STEP[heading][1]
        peak = max(
            peak,
            written
            + sum(_bits(v) for p in where for v in p)
            + _bits(swapped)
            + _bits(heading)
            + 1,
        )
    return peak


def _workspace(n: int, _: str) -> int:
    """Peak configuration plus input cursor; see b-tapemark-workspace.md.

    Past the first digit's fixed row -1 every coordinate is nonnegative and
    grows with each zero bit, so the all-zero prefix widens every mark and
    pointer at once; only the last stage is walked, on both digits.
    """
    if n == 1:
        return 746  # Both counted unary tables attain it on either row.
    weights = tuple(1 << (n - 1 - i) for i in range(n))
    lines = _b_tapemark_beside(WeightedLookup(weights, "0" * (1 << n))).splitlines()
    # The start arrow occupies no program cell.
    cells = {
        (x, y): char
        for y, line in enumerate(lines)
        for x, char in enumerate(line)
        if char not in " <"
    }
    a = grid_row_bits(n, n)
    rows, cols = 1 << a, 1 << (n - a)
    start = 3 * cols + 3
    charge = sum(_mark(*point) for point in cells) + sum(
        _mark(x, y)
        for x in range(start - cols + 1, start + cols + 1)
        for y in range(rows // 2)
    )
    # The first stage's row of one | is the turn in, so it starts a row up.
    x, y = start + cols + 1, -1
    for weight in weights[:-1]:
        charge += _mark(x, y) + _mark(x, y + 1) + _mark(x + 1, y + 1)
        south = weight // cols if cols <= weight < 1 << (n - 1) else 0
        x += 0 if south else min(weight, cols)
        y += 2 + south
    top = max(i for i, line in enumerate(lines) if line[start + 2 :][:2] == "|/")
    worst = max(_tail(cells, (start + 2, top), (x, y), digit) for digit in "01")
    return charge + worst + n.bit_length()
