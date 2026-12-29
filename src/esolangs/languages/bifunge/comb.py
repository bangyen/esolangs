"""One comb whose leaves run out and back, for the staircase mux (:mod:`.stair`).

The front inputs are read first, along snake rows and then down column 0, whose
cells above the root the pointer passes anyway.  A comb on the left routes the
pointer by them, last to first; a node over leaves ``[a, b)`` stands on the west
row of leaf ``mid - 1``, its entry in column ``depth`` and its ``VERTICAL`` one
further, a 1 going up.  Leaf ``i`` pushes half its chunk east along row
``2i`` and the rest back west along row ``2i + 1``, then turns down the bus in
column ``f + 1``, which crosses the east rows on a ``NOP``.  The last mux stage
needs no fork: its pair is pushed as ``a`` and ``a ^ b``, and ``AND``, ``XOR``
leave ``a ^ (bit & (a ^ b))``.
"""

from __future__ import annotations

from collections.abc import Callable

from esolangs.languages.bifunge._commands import Command

type _Cells = dict[tuple[int, int], int]

_DIGITS = (Command.ZERO, Command.ONE)
_AHEAD = {1: Command.RIGHT, -1: Command.LEFT}
#: The narrowest playfield.
_NARROWEST = 8


#: Lays the mux from the bus at row ``y``, column ``f + 1``, on a grid ``width``
#: wide, and returns the complemented index bits; the last argument is -1 if the
#: grid is to be mirrored, else 1.
type Mux = Callable[[_Cells, int, int, int, int], int]


def lookup(table: str, front_reads: bytes, m: int, mux: Mux) -> _Cells:
    """Return the header, the comb and its leaves, the chunks ordered for ``mux``."""
    f = (len(table).bit_length() - 1) - m
    half = 1 << (m - 1)
    width = max(f + 3 + half, _NARROWEST)
    cells: _Cells = {}
    base, rest, mirrored = _header(cells, front_reads, width, f)
    for k, command in enumerate(rest):
        _put(cells, base + k, 0, command)
    leaves: list[int] = []
    _comb(cells, leaves, base, 0, 0, 1 << f, 0)
    for i in range(1 << f):
        y = base + 2 * i
        _put(cells, y, f, Command.RIGHT)
        _put(cells, y, f + 2 + half, Command.DOWN)
        _put(cells, y + 1, f + 2 + half, Command.LEFT)
        _put(cells, y + 1, f + 1, Command.DOWN)
        for j in range(half):
            # Placeholders: the mux's sides fix the order.
            _put(cells, y, f + 2 + j, Command.ZERO)
            _put(cells, y + 1, f + 1 + half - j, Command.ZERO)
    flips = mux(cells, width, f, base + (2 << f), -1 if mirrored else 1)
    for i, prefix in enumerate(leaves):
        chunk = table[prefix << m : (prefix + 1) << m]
        order = []
        for k in range(1 << m):
            index = k ^ flips
            bit = int(chunk[index])
            if index & 1:
                bit ^= int(chunk[index ^ 1])
            order.append(_DIGITS[bit])
        y = base + 2 * i
        for j in range(half):
            cells[y, f + 2 + j] = order[j]
            cells[y + 1, f + 1 + half - j] = order[half + j]
    if mirrored:
        swap: dict[int, int] = {
            Command.LEFT: Command.RIGHT,
            Command.RIGHT: Command.LEFT,
        }
        cells = {(y, width - 1 - x): swap.get(c, c) for (y, x), c in cells.items()}
    return cells


def _put(cells: _Cells, y: int, x: int, command: int) -> None:
    assert cells.get((y, x), command) == command, (y, x)
    cells[y, x] = command


def _header(cells: _Cells, reads: bytes, width: int, f: int) -> tuple[int, bytes, bool]:
    """Lay ``reads`` on the fewest snake rows, the rest down column 0.

    Return the rows, what goes down column 0 and whether the grid is to be
    mirrored: an odd count starts west at the edge.
    """
    taken = max(0, len(reads) - ((1 << f) - 1))
    rows = 1
    while _room(rows, width) < taken:
        rows += 1
    slots, turns = _slots(rows, width)
    for (y, x), command in zip(slots, reads[:taken], strict=False):
        _put(cells, y, x, command)
    for (y, x), command in turns.items():
        _put(cells, y, x, command)
    return rows, reads[taken:], rows % 2 == 1


def _room(rows: int, width: int) -> int:
    """Return the command cells of ``rows`` snake rows (:func:`_slots`)."""
    if rows == 1:
        return width - 1
    # The first row takes width - 1 from column 0 or width - 2 from the east edge,
    # the last width - 2, the others width - 3 between their turns.
    first = width - 1 if rows % 2 == 0 else width - 2
    return first + width - 2 + (rows - 2) * (width - 3)


def _slots(
    rows: int, width: int
) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int]]:
    """Return the command cells and turns of ``rows`` snake rows ending down column 0.

    An even count starts at (0, 0) heading east; an odd one at the east edge
    heading west, drawn mirrored after.
    """
    slots: list[tuple[int, int]] = []
    turns: dict[tuple[int, int], int] = {}
    dx = 1 if rows % 2 == 0 else -1
    for y in range(rows):
        last = y == rows - 1
        if dx > 0:
            if y:
                turns[y, 1] = Command.RIGHT
            slots += [(y, x) for x in range(0 if y == 0 else 2, width - 1)]
            turns[y, width - 1] = Command.DOWN
        else:
            if y:
                turns[y, width - 1] = Command.LEFT
            start = width - 1 if y == 0 else width - 2
            slots += [(y, x) for x in range(start, 0 if last else 1, -1)]
            turns[y, 0 if last else 1] = Command.DOWN
        dx = -dx
    return slots, turns


def _comb(
    cells: _Cells, leaves: list[int], base: int, depth: int, a: int, b: int, prefix: int
) -> None:
    """Draw the nodes over leaves ``[a, b)``; ``leaves[i]`` is leaf ``i``'s chunk."""
    if b - a == 1:
        leaves.append(prefix)
        return
    mid = (a + b) // 2
    y = base + 2 * mid - 1
    _put(cells, y, depth, Command.RIGHT)
    _put(cells, y, depth + 1, Command.VERTICAL)
    _comb(cells, leaves, base, depth + 1, a, mid, prefix | 1 << depth)
    _comb(cells, leaves, base, depth + 1, mid, b, prefix)
