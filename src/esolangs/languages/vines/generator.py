"""Vines Boolean program generator: a memory table and a hex-addressed read.

One vine (column 0, value ``F``) climbs the table: ``b`` steps it to the next
cell and ``@`` writes ``F`` where the row's bit is 1, so cells 0..T-1 hold
the table as ``0``/``F``.  Memory stems size the plane at T + 2 cells.  Each
input is a seed, ``0`` or ``F``; three ``>`` and ``p`` ``<`` leaves turn it
into its bit of the row index, and the bits of one hex digit fold into one
vine by merges (NOR) each followed by ``o``.  The digit vines run diagonally
to the reader column, high digit first, where ``^`` appends each to the
reader's pointer; the reader then blooms cell ``row`` with ``*`` and writes
it to the last cell (``q d @``).  The table climb outlasts the read, so the
second generation reads it and the third changes nothing: the run halts
with the answer in the last cell.

Size:
    about 3 chars a row (``b``, newline, and ``@``, newline, per 1 bit) plus
    O(n^2) for the digits; n=4 parity: 576 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Rows 1-3 shift every input right thrice, rows 4-6 left by its position.
_SHIFTED = 7

type _Grid = dict[tuple[int, int], str]


def _put(grid: _Grid, row: int, col: int, ch: str) -> None:
    assert (row, col) not in grid
    grid[row, col] = ch


def _writer(grid: _Grid, truth_table: str) -> None:
    """Column 0: an F seed stepping cell by cell, writing each 1 row's cell."""
    _put(grid, 0, 0, "F")
    last = truth_table.rfind("1")
    row = 1
    for i in range(last + 1):
        if truth_table[i] == "1":
            _put(grid, row, 0, "@")
            row += 1
        if i < last:
            _put(grid, row, 0, "b")
            row += 1


def _inputs(
    grid: _Grid, n: int, essential: list[int], reader: int
) -> tuple[list[int], list[list[int]]]:
    """Sow the inputs in order; return their columns and the bit vines by band.

    Essential inputs fall in hex-digit bands, high digit first; an ignored
    input's seed has nothing above it and stops at once.
    """
    m = len(essential)
    position = {i: (m - 1 - rank) % 4 for rank, i in enumerate(essential)}
    band = {i: (m - 1 - rank) // 4 for rank, i in enumerate(essential)}
    inputs = [0] * n
    columns: list[list[int]] = []
    x, last = reader + 3, -1
    for i in range(n):
        if i not in position:
            inputs[i] = x
            _put(grid, 0, x, "0")
            x += 2
            continue
        if band[i] != last:
            x += last >= 0
            columns.append([])
            last = band[i]
        inputs[i] = x
        _put(grid, 0, x, "0")
        for row in range(1, _SHIFTED):
            _put(grid, row, x, "|")
            if row <= 3:
                _put(grid, row, x + 1, ">")
            elif row <= 3 + position[i]:
                _put(grid, row, x - 1, "<")
        columns[-1].append(x)
        x += 3
    return inputs, columns


def _fold(grid: _Grid, xs: list[int]) -> tuple[int, int]:
    """Step an accumulator right into each bit vine: NOR, then NOT, is OR.

    Return the digit vine's column and the row above its fold.
    """
    acc, row = xs[0], _SHIFTED
    for j, target in enumerate(xs[1:], 1):
        while acc < target:
            _put(grid, row, acc, "/")
            acc += 1
            for w in xs[j:]:
                _put(grid, row, w, "|")
            row += 1
        _put(grid, row, acc, "o")
        for w in xs[j + 1 :]:
            _put(grid, row, w, "|")
        row += 1
    return acc, row


def _grid(truth_table: str) -> tuple[_Grid, list[int]]:
    """Return the characters by (row above the ground, column) and input columns."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    grid: _Grid = {}
    _writer(grid, table)
    col = 3
    for digit in format(len(table) // 2 + 1, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    reader = col + 1
    _put(grid, 0, reader, "0")
    inputs, columns = _inputs(grid, n, essential, reader)
    digits = [_fold(grid, xs) for xs in columns]
    rise = max((row for _, row in digits), default=_SHIFTED)
    # Parallel diagonals to the reader, each arriving a row after the last.
    arrivals = []
    for start, row in digits:
        for q in range(row, rise):
            _put(grid, q, start, "|")
        at, q = start, rise
        while at > reader + 1:
            _put(grid, q, at - 1, "\\")
            at -= 1
            q += 1
        arrivals.append(q)
    row = 1
    for q in arrivals:
        while row < q:
            _put(grid, row, reader, "|")
            row += 1
        _put(grid, row, reader, "^")
        row += 1
    for ch in "*qd@":
        _put(grid, row, reader, ch)
        row += 1
    return grid, inputs


def _layout(truth_table: str) -> TemplateLayout:
    grid, inputs = _grid(truth_table)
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
