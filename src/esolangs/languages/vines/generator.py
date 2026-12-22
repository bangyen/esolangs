"""Vines Boolean program generator: a memory table and a hex-addressed read.

Writer vines, value ``F``, climb the table in columns side by side, so one
newline serves them all: ``b`` or ``d`` steps to the next cell and ``@``
writes ``F`` where the row's bit is 1.  Each pair starts from one cell, one
column going up and one down; ``^`` nudges set the cell from its hex digits
and a branch makes the pair.  Memory stems size the plane at T + 2 cells.
Each input is a seed, ``0`` or ``F``; four rows of ``<`` and ``>`` leaves turn
it into its bit of the address, and the bits of one hex digit fold into one
vine by merges (NOR) and ``o``.  The digit vines run diagonally to the reader
column, high digit first, where ``^`` appends each to the reader's pointer;
the reader then blooms its cell with ``*`` and writes it to the last cell
(``q d @``).  Where the climb outlasts the read, the second generation reads
the whole table and the third changes nothing: the run halts with the answer
in the last cell.  The complement's layout, ``o`` NOTting the read, races it.

Size:
    about 1.5 chars a row (``b`` and ``@`` per 1 bit) and a newline per row of
    columns, plus O(n^2) for the digits; n=4 parity: 201 chars.
"""

from __future__ import annotations

import itertools

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Weights of a hex digit's inputs, in input order: neighbours then never need
#: the leaf column between them on the same row.
_ORDER = (2, 3, 0, 1)

type _Grid = dict[tuple[int, int], str]


def _put(grid: _Grid, row: int, col: int, ch: str) -> None:
    assert (row, col) not in grid
    grid[row, col] = ch


def _pairs(k: int) -> int:
    """Return the pairs of writer columns: a pair costs width, saves height."""
    return 1 << max(0, (k - 5) // 3)


def _starts(k: int) -> list[tuple[int, str, int]]:
    """Return each nudged pair's seed column, start cell in hex and branch row."""
    pairs, column, out = _pairs(k), 3, []
    for i in range(1, pairs):
        digits = format((i << k) // pairs, "X")
        nudged = 2 if len(digits) == 1 else len(digits) + 2
        out.append((column, digits, nudged + column - (2 * i + 1)))
        column += len(digits) + 1
    return out


def _climb(
    grid: _Grid, row: int, col: int, bits: str, step: str, *, lead: int, guard: int = 0
) -> None:
    """Write F at each 1 of ``bits``, ``lead`` steps before the first.

    No ``@`` sits on row ``guard``: a branch arriving beside it would enter it.
    """
    pending = lead
    for bit in bits:
        if bit == "1":
            for ch in step * pending + "|" * (row + pending == guard) + "@":
                _put(grid, row, col, ch)
                row += 1
            pending = 0
        pending += 1


def _nudge(grid: _Grid, column: int, digits: str) -> int:
    """Append ``digits`` to an F vine's pointer; return the row above."""
    for c, ch in enumerate("F" + digits, column):
        _put(grid, 0, c, ch)
    _put(grid, 1, column, "^")
    rest = len(digits) - 1
    if not rest:
        return 2
    # A slanting first character would be a memory stem.
    for j in range(rest):
        _put(grid, 1, column + 2 + j, "|")
        _put(grid, 2, column + 1 + j, "\\")
    _put(grid, 2, column, "|")
    for row in range(3, 3 + rest):
        _put(grid, row, column, "^")
        for j in range(rest - row + 2):
            _put(grid, row, column + 1 + j, "\\")
    return 3 + rest


def _writers(grid: _Grid, table: str, k: int) -> int:
    """Grow the writer columns; return the first column clear of their seeds."""
    starts = _starts(k)
    span = len(table) // _pairs(k)
    guards = [branch + 1 for _, _, branch in starts] + [0]
    up, down = (span + 1) // 2, span // 2
    _put(grid, 0, 0, "F")
    _put(grid, 0, 1, "F")
    _climb(grid, 1, 1, table[:up], "b", lead=0, guard=guards[0])
    # The last two cells are the spare one and the answer's.
    _climb(grid, 1, 0, table[::-1][:down], "d", lead=3)
    for i, (column, digits, branch) in enumerate(starts, 1):
        row, col = _nudge(grid, column, digits), 2 * i + 1
        for j in range(column - col):
            _put(grid, row + j, column - 1 - j, "\\")
        _put(grid, branch, col, "|")
        _put(grid, branch, col - 1, "\\")
        # Buds take only a straight vine.
        _put(grid, branch + 1, col - 1, "|")
        cell = int(digits, 16)
        above, below = table[cell : cell + up], table[cell - down : cell][::-1]
        _climb(grid, branch + 1, col, above, "b", lead=0, guard=guards[i])
        _climb(grid, branch + 2, col - 1, below, "d", lead=1)
    return starts[-1][0] + len(starts[-1][1]) + 1 if starts else 3


def _weights(k: int) -> list[list[int]]:
    """Return the essential inputs' address weights by hex digit, high first."""
    return [
        [low + p for p in _ORDER if low + p < k]
        for low in range((k - 1) // 4 * 4, -1, -4)
    ]


def _inputs(
    grid: _Grid, n: int, essential: list[int], reader: int
) -> tuple[list[int], list[list[int]]]:
    """Sow the inputs in order; return their columns and the bit vines by digit.

    An ignored input's seed, under a leaf or nothing, stops at once.
    """
    k = len(essential)
    weights = [(d, w % 4) for d, ws in enumerate(_weights(k)) for w in ws]
    place = dict(zip(essential, weights, strict=True))
    inputs: list[int] = []
    columns: list[list[int]] = []
    # The next column free of seeds, and the next clear of the last bit's leaves.
    free, x = reader + 1, reader + 2
    for i in range(n):
        if i not in place:
            inputs.append(free)
            _put(grid, 0, free, "0")
            free += 1
            continue
        digit, position = place[i]
        if digit == len(columns):
            x += digit > 0
            columns.append([])
        x = max(x, free)
        inputs.append(x)
        columns[-1].append(x)
        _put(grid, 0, x, "0")
        side, leaf = (1, ">") if position < 2 else (-1, "<")
        for row in range(1, _shifted(k) + 1):
            _put(grid, row, x, "|")
            if row <= 3:
                _put(grid, row, x + side, leaf)
        if position in (1, 2):
            _put(grid, 4, x - side, "<" if position == 1 else ">")
        free, x = x + 1, x + 2
    return inputs, columns


def _shifted(k: int) -> int:
    """Return the rows of leaves: three to one end, one back for the middle bits."""
    return min(k, 1) * 3 + (k > 1)


def _grow(grid: _Grid, row: int, at: int, to: int, ch: str = "") -> None:
    """Put the character taking a vine from point ``at`` to ``to`` on ``row``."""
    path = "/" if to > at else "\\" if to < at else "|"
    _put(grid, row, min(at, to), ch or path)


def _fold(grid: _Grid, xs: list[int], row: int) -> tuple[int, int]:
    """OR the bit vines: pairs merge (NOR), and ``o`` rides their way together.

    Return the digit vine's point and the row above its fold.
    """
    # Ignored inputs' seeds may part the bits: slant them back to every other.
    ends = [xs[0] + 2 * j for j in range(len(xs))]
    slant = max(x - end for x, end in zip(xs, ends, strict=True))
    # A straight row follows, as / right after a backslash is a crease.
    slant += slant > 0
    for x, end in zip(xs, ends, strict=True):
        for j in range(slant):
            _grow(grid, row + j, max(x - j, end), max(x - j - 1, end))
    row, x = row + slant, xs[0]
    if len(xs) == 1:
        return x, row
    # Each vine's points by row; a merge leaves one vine, which o inverts.
    paths: dict[int, list[tuple[int, ...]]] = {
        2: [(x, x + 1), (x + 2, x + 1)],
        3: [(x, x + 1, x + 2), (x + 2, x + 1), (x + 4, x + 4, x + 3, x + 3)],
        4: [(x, x + 1, x + 2), (x + 2, x + 1), (x + 4, x + 5, x + 4), (x + 6, x + 5)],
    }
    for path in paths[len(xs)]:
        for j, (at, to) in enumerate(itertools.pairwise(path)):
            _grow(grid, row + j, at, to)
    if len(xs) == 2:
        _grow(grid, row + 1, x + 1, x + 1, "o")
        return x + 1, row + 2
    _grow(grid, row + 2, x + 2, x + 3, "o")
    if len(xs) == 4:
        _grow(grid, row + 2, x + 4, x + 3, "o")
    _grow(grid, row + 3, x + 3, x + 3, "o")
    return x + 3, row + 4


def _grid(truth_table: str, *, invert: bool = False) -> tuple[_Grid, list[int]]:
    """Return the characters by (row above the ground, column) and input columns.

    ``invert`` writes the complement table and NOTs the read (``o`` above
    ``*``), so a table of mostly ones writes few cells.
    """
    n = _validate_truth_table(truth_table)
    if invert:
        truth_table = truth_table.translate(str.maketrans("01", "10"))
    essential = essential_inputs(truth_table, n)
    k = len(essential)
    # Address bit w reads the essential input of weight w.
    weights = [w for digit in _weights(k) for w in digit]
    ranked = sorted(zip(weights, essential, strict=True), reverse=True)
    table = read_at(truth_table, [i for _, i in ranked], n)
    grid: _Grid = {}
    # A column clear: a stem's vine would enter an @ beside it.
    col = _writers(grid, table, k) + 1
    for digit in format(len(table) // 2 + 1, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    reader = col - 1
    _put(grid, 0, reader, "0")
    inputs, columns = _inputs(grid, n, essential, reader)
    digits = [_fold(grid, xs, _shifted(k) + 1) for xs in columns]
    rise = max((row for _, row in digits), default=1)
    # Parallel diagonals to the reader, each arriving a row after the last.
    top = 1
    for start, low in digits:
        for row in range(low, rise):
            _put(grid, row, start, "|")
        arrival = rise + start - reader - 1
        for j in range(start - reader - 1):
            _put(grid, rise + j, start - 1 - j, "\\")
        for row in range(top, arrival):
            _put(grid, row, reader, "|")
        _put(grid, arrival, reader, "^")
        top = arrival + 1
    for row, ch in enumerate("*oqd@" if invert else "*qd@", top):
        _put(grid, row, reader, ch)
    return grid, inputs


def _layout(truth_table: str) -> TemplateLayout:
    """Return the shorter of the table's layout and its complement's.

    The complement wins on tables of mostly ones ([ablations.complement_writers]).
    """
    return min(
        (_drawn(*_grid(truth_table, invert=invert)) for invert in (False, True)),
        key=lambda layout: len(layout.source),
    )


def _drawn(grid: _Grid, inputs: list[int]) -> TemplateLayout:
    height = max(r for r, _ in grid) + 1
    width = max(c for _, c in grid) + 1
    slots = set(inputs)
    parts: list[str | InputSlot] = []
    for r in range(height - 1, 0, -1):
        line = "".join(grid.get((r, c), " ") for c in range(width)).rstrip()
        parts.append(line + "\n")
    ground = "".join(grid.get((0, c), " ") for c in range(width)).rstrip()
    start = 0
    for c in sorted(slots):
        parts.append(ground[start:c])
        parts.append(_INPUT)
        start = c + 1
    parts.append(ground[start:])
    return layout_fragments(tuple(part for part in parts if part != ""))


def vines(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vines_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vines_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout: every row's columns are fixed by the vines."""
    return request.template_source()
