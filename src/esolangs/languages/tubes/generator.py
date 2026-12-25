"""Tubes Boolean program generator: the table in memory, indexed by pointer moves.

Row 0 writes the lookup table right to left into memory row 0, a ``◉`` per
1 entry and a ``═`` (memory pointer one cell right) between entries, so the
pointer ends on entry 0.  ``╖`` drops the pointer to memory row 1, and row 1
runs left through one gadget per input. ``◇`` reads the bit, and ``╤`` sends
a 1 left with a memory move, then ``w - 1`` ``═`` cells reach a fresh 0.
A 0 goes down around a plain detour. ``◉`` on both arms makes the cell 1,
which takes the merging ``┬`` left. A weight-0 input is a bare ``◇``.
``╚`` lifts the pointer onto the indexed entry, and ``◆`` prints it.

The weights are the essential inputs' binary place values, or inputs the table
cannot tell apart share a weight, whichever draws shorter, the table by a count a
class: the even inputs' count above the odd ones' at n=10 is 210 chars
against 1,805 ([ablations.class_weights]).

Plane: from 64 entries the table can instead fill a block of memory R
rows by C columns, written by a snake of R code rows; high inputs move the
pointer down a row per C of weight and low inputs right, so the unary
moves are about R + C cells, not T (:func:`_plane`).  A cell may hold two
rows: the last input picks one after the climb, and a decoder of 15 rows
prints it (:func:`_decode_pair`).

Walk: a table few states answer is walked, the state being the function
pointer's lane and the memory pointer counting the inputs, three rows a state
(:mod:`.walk`): n=12 two adjacent ones 132 cells.

All race on grid area, the lookup winning ties.

Size:
    At most 3max(2T, T + 3n + 4) cells.
    n=4 parity: 63 chars (lookup); n=10 random 1847: 1,769 chars,
    n=13 random 1847: 12,083 chars (both planes).
    A plane is R + 2 rows: its widest snake row, gadget columns and climb.
"""

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.tubes.walk import walk
from esolangs.runtime._program import Program


def _writes(table: str) -> str:
    """Write ``table`` right to left, ending on entry 0."""
    return "═".join("◉" * (bit == "1") for bit in reversed(table))


def _walk(weights: tuple[int, ...]) -> tuple[str, str]:
    """Return the two rows that index by ``weights`` and lift, entry last.

    The beam enters at the right end heading left.  A 0 moves its input's
    weight; one ``◉`` more after a read, and a 1 does, as a negative weight
    wants.
    """
    mid, low = ["┘"], [" "]
    for weight in weights:
        if weight:
            if weight < 0:
                mid.append("◇")
                low.append(" ")
            mid += ["◇" if weight > 0 else "◉", "╤"]
            low += [" ", "┘"]
            mid += ["═" * (abs(weight) - 1), "◉", "┬"]
            low += ["─" * (abs(weight) - 1), "◉", "└"]
        else:
            mid.append("◇")
            low.append(" ")
    mid.append("┌┐◆▷")
    low.append("┘╚")
    right, left = "".join(mid)[::-1], "".join(low)[::-1]
    return right, left.rjust(len(right))


def _draw(lookup: SignedSum) -> str:
    """Draw ``lookup``; rows 1 and 2 are listed right to left."""
    top = "▶" + _writes(lookup.outputs) + "╖"
    right, left = _walk(lookup.weights)
    # Row 1 ends under the ``╖``; pad whichever side starts left of the other.
    shift = len(top) - len(right)
    pad = " " * max(0, shift)
    return "\n".join(
        (
            " " * max(0, -shift) + top,
            pad + right,
            (pad + left).rstrip(),
        )
    )


#: Whether a plane's cells hold a row or two.
_PAIRED = (False, True)

type _Canvas = dict[tuple[int, int], str]


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for i, ch in enumerate(text):
        canvas[(x + i, y)] = ch


def _plane_hi(canvas: _Canvas, x: int, y: int, w: int) -> int:
    """Draw a high input heading down from ``(x, y)``; return its last row.

    ``╢`` sends a 0 down its double arm, landing ``w`` rows down on a fresh
    0 that takes ``┤`` down; a 1 detours left and ``◉`` makes it 2, which
    takes ``┤`` down from the side.
    """
    canvas[(x, y)] = "◇"
    if not w:
        return y
    k = max(w - 1, 1)
    canvas[(x, y + 1)] = "╢"
    canvas[(x - 1, y + 1)] = "┌"
    for i in range(k):
        canvas[(x, y + 2 + i)] = "║" if w > 1 else "│"
        canvas[(x - 1, y + 2 + i)] = "│" if i else "◉"
    canvas[(x, y + 2 + k)] = "┤"
    canvas[(x - 1, y + 2 + k)] = "└"
    return y + 2 + k


def _plane_lo(canvas: _Canvas, x: int, y: int, w: int) -> int:
    """Draw a low input heading east from ``(x, y)``; return its last column.

    The mirror of :func:`_plane_hi`: a 0 moves right ``w``, a 1 detours up.
    """
    canvas[(x, y)] = "◇"
    if not w:
        return x
    k = max(w - 1, 1)
    canvas[(x + 1, y)] = "╧"
    canvas[(x + 1, y - 1)] = "┌"
    for i in range(k):
        canvas[(x + 2 + i, y)] = "═" if w > 1 else "─"
        canvas[(x + 2 + i, y - 1)] = "─" if i else "◉"
    canvas[(x + 2 + k, y)] = "┴"
    canvas[(x + 2 + k, y - 1)] = "┐"
    return x + 2 + k


#: The decoder in columns 1 to 3 right of the climb, from row 0: past the last
#: read, the upper lane tells 0 and 1 from 2 and 3, the lower adds 1 and does
#: the same.
_DECODER = (
    "─═┐",
    "┌┐◇",
    "◆◉│",
    "▷◉│",
    "┌┼╡",
    "◆◉│",
    "▷◆│",
    " ▷│",
    " ┌╛",
    " ◉ ",
    "┌┼┐",
    "◉◆◉",
    "◉▷◆",
    "◆ ▷",
    "▷  ",
)


def _paired(table: str) -> list[int]:
    """Return a value for each two rows, which :data:`_DECODER` tells apart.

    One more, a value is where its answers stand in the cycle 1100.
    """
    values = {"01": 0, "00": 1, "10": 2, "11": 3}
    return [values[table[at : at + 2]] for at in range(0, len(table), 2)]


def _decode_pair(canvas: _Canvas, x: int) -> None:
    """Read the last input right of a climb in column ``x``, and print by it.

    The climb arrives at row 1 on the pair.  A ``═`` steps onto the next cell
    for the read, whose splitter steps back on either side.  Each lane's ``┼``
    sends 0 and 3 one way, 1 and 2 the others.
    """
    _put(canvas, x, 0, "┌")
    canvas[(x, 1)] = "◉"
    for row, text in enumerate(_DECODER):
        for col, ch in enumerate(text, x + 1):
            if ch != " ":
                canvas[(col, row)] = ch


def _plane(lookup: WeightedLookup, cols: int, *, paired: bool) -> str | None:
    """Write ``lookup`` as a block of ``cols`` columns; None if it cannot.

    Entry ``(hi, lo)`` sits at memory ``(cols-1-lo, rows-1-hi)``, written
    by a snake whose rows alternate direction.  The reader starts one row
    below the block: each high input's 0 moves down ``w // cols`` cells, in
    columns of gadgets left of the snake, then each low input's 0 moves
    right ``w`` along a band under it, and a climb of ``rows`` lands on the
    entry.  Only fresh cells are landed on.

    ``paired`` cells hold two rows each, and the last input is read at the
    top, so it must be essential.
    """
    weights = lookup.weights
    paint = [int(bit) for bit in lookup.table]
    if paired:
        if weights[-1] != 1:
            return None
        paint = _paired(lookup.table)
        weights = tuple(weight // 2 for weight in weights[:-1])
    size = len(paint)
    rows = size // cols
    # Below 64 entries no plane won any of 200 random tables at n=5.
    if len(lookup.table) < 64 or rows < 2 or rows % 2 or size & (size - 1):
        return None
    last = max((i for i, w in enumerate(weights) if w >= cols), default=-1)
    high = [w // cols for w in weights[: last + 1]]
    low = weights[last + 1 :]
    # High gadgets fill columns of rows - 2 cells; the last may take one more.
    columns: list[list[int]] = [[]]
    used = 0
    for w in high:
        h = 1 if not w else 3 + max(w - 1, 1)
        if used + h > rows - 2 and columns[-1]:
            columns.append([])
            used = 0
        columns[-1].append(w)
        used += h
    if used > rows - 1 or any(h > 1 and h + 3 > rows for h in high):
        return None
    canvas: _Canvas = {}
    entries = [
        [paint[(rows - 1 - y) * cols + cols - 1 - x] for x in range(cols)]
        for y in range(rows)
    ]
    right = cols + max(map(sum, entries))
    for y, row_cells in enumerate(entries):
        cells = "═".join("◉" * cell for cell in row_cells[:: 1 - 2 * (y % 2)])
        cells = cells.ljust(right - 1, "─")
        if y % 2 == 0:
            _put(canvas, 0, y, ("└" if y else "▶") + cells + "╖")
        else:
            end = "╓" if y < rows - 1 else "─"
            _put(canvas, 0, y, end + cells[::-1] + "┘")
    # The return column climbs from the snake's end; each later one from
    # the bottom of the column before.
    x, y = -1, rows - 1
    canvas[(x, y)] = "└"
    for n_col, column in enumerate(columns):
        for row in range(1, y):
            canvas[(x, row)] = "│"
        canvas[(x, 0)] = "┐"
        x -= 1
        canvas[(x, 0)] = "╓" if not n_col else "┌"  # ╓ steps onto the scratch
        y = 0
        for w in column:
            y = _plane_hi(canvas, x, y + 1, w)
        if n_col < len(columns) - 1:
            _put(canvas, x - 2, y + 1, "└─┘")
            x, y = x - 2, y + 1
    for row in range(y + 1, rows + 1):
        canvas[(x, row)] = "│"
    canvas[(x, rows + 1)] = "└"
    for w in low:
        x = _plane_lo(canvas, x + 1, rows + 1, w)
    for col in range(x + 1, max(right + 1, x + 2)):
        canvas[(col, rows + 1)] = "─"
    x = max(right + 1, x + 2)
    canvas[(x, rows + 1)] = "╜"
    for row in range(2, rows + 1):
        canvas[(x, row)] = "║"
    if paired:
        _decode_pair(canvas, x)
    else:
        _put(canvas, x, 0, "▷")
        _put(canvas, x, 1, "◆")
    left = min(cx for cx, _ in canvas)
    return _render({(cx - left, cy): ch for (cx, cy), ch in canvas.items()})


def _render(canvas: _Canvas) -> str:
    top = min(y for _, y in canvas)
    rows: dict[int, dict[int, str]] = {}
    for (x, y), ch in canvas.items():
        rows.setdefault(y - top, {})[x] = ch
    return "\n".join(
        "".join(row.get(x, " ") for x in range(max(row, default=-1) + 1))
        for row in (rows.get(y, {}) for y in range(max(rows) + 1))
    )


def tubes(truth_table: str) -> str:
    """Build a Tubes program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The cell right of the one the inputs land in is still 0.
        return "▶" + "◇" * n + "═" + "◉" * int(bit) + "◆▷"
    projected = input_weights(truth_table, n)
    candidates = [SignedSum(projected.weights, 0, projected.table)]
    candidates += signed_sums(projected)
    programs: list[str | None] = [min(map(_draw, candidates), key=len)]
    sides = range(1, len(projected.table).bit_length())
    programs += [
        _plane(projected, 1 << side, paired=paired)
        for paired in _PAIRED
        for side in sides
    ]
    if found := machine(truth_table):
        programs.append(walk(found, n))
    return min(filter(None, programs), key=grid_rank)


def tubes_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return tubes(request.table)
