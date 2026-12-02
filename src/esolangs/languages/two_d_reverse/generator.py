"""2D-Reverse template: the table written into memory 2, indexed by the inputs.

Row ``$`` embeds the inputs into memory 1 heading east, ``+`` for 1 and
``.`` for 0, a ``1`` after each, leaving memory pointer 1 on a zero cell.
The pointer then climbs a serpentine that writes the table into memory 2,
a memory row per program row: ``2`` steps memory pointer 2, and ``+s``
makes a cell nonzero (the ``+`` on the zero cell under pointer 1, the swap
moving it).  The ``2`` in each turn steps pointer 2 north.  The serpentine
ends at the table's top-right cell; a column returns the program pointer
to an index line below, heading west.

On the line, ``1`` steps pointer 1 back over the inputs, and each input
the table reads has a block: ``X`` sends 1 north and 0 south, a path moves
pointer 2 on one side only, and ``x`` joins the two paths again (the input
is still under pointer 1, and ``x`` turns them the opposite ways).  The
highest inputs' paths run west over 1, 2, 4, ... cells, the lowest
inputs' run down columns of 1, 2, 4, ... cells for a 0, so pointer 2 ends
on the row's cell.  ``s`` swaps it to memory 1; ``X`` sends nonzero to a
``+`` on a fresh cell, zero straight to ``@``.  When the table has more 1s
than 0s it stores the complement and the two exits swap.  Inputs the
table ignores are embedded and stepped over but never tested; a constant
table is the input row and its bit.

Size:
    About 3 chars per row of the table read: a ``2`` per cell, ``+s`` per
    stored 1, and every other turn a row of padding.
    n=4 parity: 183 chars; n=10 random 1847: 5,009 chars.

Decisions:
    A decision tree (the probe) cannot share subtrees here: paths may
    only join where a stored bit tells them apart.  It took 9,768 chars at
    n=8 random 1847 against 1,383 for the table.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.two_d_reverse.descriptor import PAIR, TEMPLATE_CHAR

type _Canvas = dict[tuple[int, int], str | InputSlot]
_INPUT = InputSlot(1, PAIR)


def two_d_reverse(truth_table: str) -> str:
    """Return a template whose first output line is ``1 0`` or ``0 0``."""
    return _layout(truth_table).source


def _table(
    truth_table: str, n: int, used: list[int]
) -> tuple[list[int], list[int], list[list[bool]], bool]:
    """Vertical and horizontal inputs, the stored bit per memory cell, inverted.

    Cell ``[r][c]`` sits ``c`` west of the table's east column and ``r``
    rows up; a horizontal input j moves pointer 2 west 2^j for a 1, a
    vertical input j moves it south 2^j for a 0.
    """
    # Within 1.4% of the best b on random tables at n = 4..12 (453 against
    # 447 at n = 6, the best elsewhere).
    b = max(1, (len(used) - 2) // 2)
    vert, horiz = used[:b], used[b:]
    cells = []
    for r in range(1 << b):
        row = []
        for c in range(1 << len(horiz)):
            bits = {i: r >> j & 1 for j, i in enumerate(vert)}
            bits |= {i: c >> j & 1 for j, i in enumerate(horiz)}
            index = sum(bits.get(i, 0) << (n - 1 - i) for i in range(n))
            row.append(truth_table[index] == "1")
        cells.append(row)
    ones = sum(map(sum, cells))
    inverted = 2 * ones > len(cells) * len(cells[0])
    stored = [[bit != inverted for bit in row] for row in cells]
    return vert, horiz, stored, inverted


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for k, ch in enumerate(text):
        canvas[(x + k, y)] = ch


def _column(canvas: _Canvas, x: int, y: int, text: str, step: int) -> None:
    for k, ch in enumerate(text):
        canvas[(x, y + step * k)] = ch


def _write(canvas: _Canvas, stored: list[list[bool]], width: int) -> int:
    """Write the serpentine (rows 0..2B-2); return its right turn column."""
    rows = []
    for r, bits in enumerate(stored):
        # Even memory rows run west from the east column, odd ones back east.
        order = bits if r % 2 == 0 else bits[::-1]
        rows.append("2".join("+s" if bit else "" for bit in order))
    right = max(max(map(len, rows)) + 1, width)
    count = len(stored)
    for r, seq in enumerate(rows):
        y = 2 * count - 2 - 2 * r
        pad = "." * (right - 1 - len(seq))
        _put(canvas, 1, y, pad + seq[::-1] if r % 2 == 0 else seq + pad)
        last = r == count - 1
        if r % 2 == 0:
            _put(canvas, 0, y, "\\")
            canvas[(right, y)] = "\\"
            if not last:
                _put(canvas, 0, y - 1, "2")
                _put(canvas, 0, y - 2, "/")
        elif not last:
            canvas[(right, y)] = "/"
            canvas[(right, y - 1)] = "2"
            canvas[(right, y - 2)] = "\\"
    return right


def _index(
    canvas: _Canvas, n: int, vert: list[int], horiz: list[int], line: int
) -> None:
    """The index line at row ``line``, left to right, and its blocks."""
    _put(canvas, 0, line, "Xs1")
    x = 3
    for i in range(n):
        if i in horiz:
            span = 1 << horiz.index(i)
            _put(canvas, x, line, "x" + " " * span + "X")
            _put(canvas, x, line - 1, "/" + "2" * span + "\\")
            _put(canvas, x, line + 1, "\\" + "." * span + "/")
            x += span + 2
        elif i in vert:
            depth = 1 << vert.index(i)
            _put(canvas, x, line, "xX")
            _put(canvas, x, line - 1, "/\\")
            for m in range(1, depth + 1):
                _put(canvas, x, line + m, ".2")
            _put(canvas, x, line + depth + 1, "\\/")
            x += 2
        _put(canvas, x, line, "1")
        x += 1


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if not used:
        tail = "+@" if truth_table[0] == "1" else "@"
        inputs: list[str | InputSlot] = [_INPUT, "1"] * n
        return layout_fragments(("$", *inputs, tail), char=TEMPLATE_CHAR)
    vert, horiz, stored, inverted = _table(truth_table, n, used)
    canvas: _Canvas = {}
    width = 4 + n + sum(2 if i in vert else (1 << horiz.index(i)) + 2 for i in used)
    right = _write(canvas, stored, max(width, 2 * n + 5))
    count = len(stored)
    line = 2 * count + 1
    # The input row, turning north into the serpentine's first row.
    _put(canvas, 3, line - 2, "$")
    for i in range(n):
        canvas[(4 + 2 * i, line - 2)] = _INPUT
        canvas[(5 + 2 * i, line - 2)] = "1"
    _put(canvas, 4 + 2 * n, line - 2, "." * (right - 4 - 2 * n) + "/")
    # The return column from the serpentine's top row down to the line.
    canvas[(right, 0)] = "."
    _put(canvas, right + 1, 0, "\\")
    for y in range(1, line):
        canvas[(right + 1, y)] = "."
    _put(canvas, 3, line, "." * (right - 3) + "./")
    _index(canvas, n, vert, horiz, line)
    # Exits: nonzero north to a + on a fresh cell, zero south to @; when
    # inverted, nonzero north to @ on a fresh cell, zero south to the +.
    if inverted:
        _column(canvas, 0, line - 1, "1@", -1)
        _column(canvas, 0, line + 1, "1\\", 1)
        _put(canvas, 1, line + 2, "+@")
    else:
        _column(canvas, 0, line - 1, "1/", -1)
        _put(canvas, 1, line - 2, "+@")
        canvas[(0, line + 1)] = "@"
    return _render(canvas)


def _render(canvas: _Canvas) -> TemplateLayout:
    rows: dict[int, dict[int, str | InputSlot]] = {}
    for (x, y), ch in canvas.items():
        rows.setdefault(y, {})[x] = ch
    parts: list[str | InputSlot] = []
    for y in range(max(rows) + 1):
        row = rows.get(y, {})
        parts.extend(row.get(x, " ") for x in range(max(row) + 1 if row else 0))
        parts.append("\n")
    return layout_fragments(tuple(parts[:-1]), char=TEMPLATE_CHAR)


def two_d_reverse_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def two_d_reverse_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The one layout: every cell's position is part of the program."""
    return request.template_source()
