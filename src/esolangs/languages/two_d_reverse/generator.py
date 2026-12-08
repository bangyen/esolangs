"""2D-Reverse template: a table lookup or a decision diagram, the shorter.

Lookup: row ``$`` embeds the inputs into memory 1 heading east, ``+`` for 1 and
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
``+`` on a fresh cell, zero straight to ``@``.  Inputs the table ignores
are embedded and stepped over but never tested; a constant table is the
input row and its bit.

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, level d
testing input d: a row back west rewinds pointer 1 to input 0.  ``X``
sends 0 north and 1 south; a ``1`` per level steps the pointer on.  The
language is reversible, so two paths meet only on an ``x`` that tells them
apart by the cell: :func:`_merge` tags the input's spent cell first.
Edges into a constant halt where they branch. From fourteen inputs
the lookup is limited by its painted cell count; a spatial tree is
available when neither a small lookup nor a shared diagram fits.

Size:
    A lookup costs about 3 chars per row of the table read: a ``2`` per cell, ``+s`` per
    stored 1, and every other turn a row of padding.
    n=4 parity: 183 chars; n=10 random 1847: 5,009 chars (both lookups).
    n=14 random 1847: 1,826,569 chars.
    A diagram costs a few columns a level and three rows a node.

Decisions:
    The two race on characters, the lookup winning ties.  The diagram
    wins on narrow tables (at most three subtables a level) by 27% at
    n=6, 64% at n=8 and 85% at n=10, and loses on random ones.
"""

from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import essential_inputs
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.two_d_reverse.descriptor import PAIR, TEMPLATE_CHAR
from esolangs.languages.two_d_reverse.interpreter import _BACK, _SLASH, _STEP

type _Canvas = dict[tuple[int, int], str | InputSlot]
type _Edges = dict[int, list[tuple[int, int | None]]]
_INPUT = InputSlot(1, PAIR)
#: Diagram rows start under the input row and the rewind row.
_TOP = 2


def two_d_reverse(truth_table: str) -> str:
    """Return a template whose first output line is ``1 0`` or ``0 0``."""
    return _layout(truth_table).source


def _table(
    truth_table: str, n: int, used: list[int]
) -> tuple[list[int], list[int], list[list[bool]]]:
    """Vertical and horizontal inputs and the stored bit per memory cell.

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
    return vert, horiz, cells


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
    marks = truth_table.count("1") >> (n - len(used))
    if n >= 14 and marks > len(truth_table) // n:
        best = _spatial_tree(truth_table, n)
    else:
        best = _lookup(truth_table, n, used)
    size = _chars(best)
    # Pitch 3 is smaller; 4 leaves a join row where 3 runs out of them.
    for pitch in (3, 4):
        diagram = _diagram(truth_table, n, pitch)
        if diagram is not None and _chars(diagram) < size:
            best, size = diagram, _chars(diagram)
    return _render(best)


def _spatial_tree(table: str, n: int) -> _Canvas:
    """Fit the two exits in a rectangle split perpendicular to the arrival."""
    east, north, west, south = range(4)
    width, height = 14 << (n // 2), 14 << ((n + 1) // 2)
    left, top = 2 * n + 4, 3
    root_row = top + height // 2
    canvas: _Canvas = {(0, 0): "$"}
    for i in range(n):
        canvas[(2 * i + 1, 0)] = _INPUT
        canvas[(2 * i + 2, 0)] = "1"
    canvas[(2 * n + 1, 0)] = "\\"
    _put(canvas, n, 1, "/" + "1" * n + "/")
    canvas[(n, root_row)] = "\\"

    def route(x: int, y: int, heading: int, moves: tuple[int, ...]) -> tuple[int, int]:
        for way in moves:
            if way != heading:
                canvas[(x, y)] = "/" if way == _SLASH[heading] else "\\"
            dx, dy = _STEP[way]
            x, y, heading = x + dx, y + dy, way
        return x, y

    def advance(x: int, y: int, way: int) -> None:
        # Only an eastward 1 advances to the next input.
        if way == east:
            canvas[(x + 1, y)] = "1"
        elif way == west:
            route(
                x - 3,
                y,
                west,
                (south, east, east, south, west, west, west, north, north, west),
            )
            canvas[(x - 2, y + 1)] = "1"
        else:
            _, dy = _STEP[way]
            route(x, y + dy, way, (east, east, way, west, west, way))
            canvas[(x + 1, y + dy)] = "1"

    def branch(x: int, y: int, w: int, h: int, heading: int, lo: int, hi: int) -> None:
        cx, cy = x + w // 2, y + h // 2
        if hi - lo == 1:
            if table[lo] == "0":
                canvas[(cx, cy)] = "@"
            else:
                moves = (south, east) if heading == west else (east,)
                _put(canvas, *route(cx, cy, heading, moves), "+@")
            return
        canvas[(cx, cy)] = "X"
        mid = (lo + hi) // 2
        for bit, way in enumerate((_SLASH[heading], _BACK[heading])):
            advance(cx, cy, way)
            dx, dy = _STEP[way]
            cw, ch = (w // 2, h) if dx else (w, h // 2)
            branch(
                x + cw * (dx > 0),
                y + ch * (dy > 0),
                cw,
                ch,
                way,
                lo if not bit else mid,
                mid if not bit else hi,
            )

    branch(left, top, width, height, east, 0, len(table))
    return canvas


def _lookup(truth_table: str, n: int, used: list[int]) -> _Canvas:
    vert, horiz, stored = _table(truth_table, n, used)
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
    # Exits: nonzero north to a + on a fresh cell, zero south to @.
    _column(canvas, 0, line - 1, "1/", -1)
    _put(canvas, 1, line - 2, "+@")
    canvas[(0, line + 1)] = "@"
    return canvas


def _diagram(truth_table: str, n: int, pitch: int) -> _Canvas | None:
    """The quasi-reduced diagram flowing east, or None if a join lacks a row.

    Level d's nodes sit on rows ``pitch`` or more apart, pointer 1 on input
    d: ``X`` turns 0 north and 1 south onto the edge rows beside the node.
    """
    ids = subtree_ids(truth_table)
    levels = []
    for d in range(n):
        level: dict[int, tuple[int, int]] = {}
        below = ids[d + 1]
        for k, node in enumerate(ids[d]):
            level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        levels.append(level)
    canvas: _Canvas = {}
    # The input row, a row back west rewinding pointer 1 to input 0, and a
    # column down to the root's row.
    _put(canvas, 0, 0, "$")
    for i in range(n):
        canvas[(1 + 2 * i, 0)] = _INPUT
        canvas[(2 + 2 * i, 0)] = "1"
    _put(canvas, 2 * n + 1, 0, "\\")
    _put(canvas, n, 1, "/" + "1" * n + "/")
    _put(canvas, n, _TOP + 1, "\\")
    rows = {ids[0][0]: _TOP + 1}
    x = n + 1
    for d, level in enumerate(levels):
        edges, wide = _branch(canvas, level, rows, x, pitch)
        if not edges:
            break
        joins = _join_rows(edges)
        if joins is None:
            return None
        x, final = _merge(canvas, edges, joins, x + 2 + wide)
        for row in final.values():
            canvas[(x, row)] = "1"
        x, rows = _spread(canvas, final, levels[d + 1], x + 1, pitch)
    return canvas


def _branch(
    canvas: _Canvas,
    level: dict[int, tuple[int, int]],
    rows: dict[int, int],
    b: int,
    pitch: int,
) -> tuple[_Edges, bool]:
    """Branch column ``b``; return each child's (row, bit) edges.

    An edge into a constant halts at once: ``@`` when the input's cell
    already holds the answer, ``s`` zeroing it from untouched memory 2, or
    ``+`` heading east.  ``wide`` is set when a halt needs two more columns.
    """
    edges: _Edges = {}
    wide = False
    for node, (zero, one) in level.items():
        if node < 2:  # a constant: it halted as a child a level up
            continue
        r = rows[node]
        if zero == one:  # the input is ignored: no test, bit unknown
            edges.setdefault(zero, []).append((r, None))
            continue
        canvas[(b, r)] = "X"
        for row, bit, child, turn in ((r - 1, 0, zero, "/"), (r + 1, 1, one, "\\")):
            if child == bit:
                canvas[(b, row)] = "@"
            elif child > 1:
                canvas[(b, row)] = turn
                edges.setdefault(child, []).append((row, bit))
            elif bit and pitch > 3:  # room below for the halt
                _column(canvas, b, row, "s@", 1)
            else:
                _put(canvas, b, row, turn + ("s" if bit else "+") + "@")
                wide = True
    return edges, wide


def _join_rows(edges: _Edges) -> dict[int, int] | None:
    """A free row between each merged child's lowest two edges, or None.

    The tightest children pick first; edge rows and other picks are taken.
    """
    taken = {row for pairs in edges.values() for row, _ in pairs}
    joins = {}
    merged = [child for child, pairs in edges.items() if len(pairs) > 1]
    lowest = {child: sorted(edges[child], reverse=True)[:2] for child in merged}
    for child in sorted(merged, key=lambda c: lowest[c][0][0] - lowest[c][1][0]):
        (low, _), (high, _) = lowest[child]
        row = next((y for y in range(high + 1, low) if y not in taken), None)
        if row is None:
            return None
        joins[child] = row
        taken.add(row)
    return joins


def _merge(
    canvas: _Canvas, edges: _Edges, joins: dict[int, int], x: int
) -> tuple[int, dict[int, int]]:
    """Join each child's edges into one path; return the next column and rows.

    ``x`` joins a path heading north on a nonzero cell with one heading
    south on a zero cell, both leaving east.  Paths only meet where the
    cell tells them apart, so the input's cell becomes a tag: the lowest
    edge rises with it made nonzero (``+``), the others descend with it
    zeroed (``C``, which turns (1, 0) into (0, -1)), and a ``+`` between
    joins keeps the merged path nonzero.  The cell is never read again.
    """
    norm = x - 1
    final = {}
    for child, unsorted in edges.items():
        pairs = sorted(unsorted, reverse=True)
        if len(pairs) == 1:
            final[child] = pairs[0][0]
            continue
        if pairs[0][1] != 1:
            canvas[(norm, pairs[0][0])] = "+"
        for row, bit in pairs[1:]:
            if bit != 0:
                canvas[(norm, row)] = "C"
        canvas[(x, pairs[0][0])] = "/"
        canvas[(x, pairs[1][0])] = "\\"
        canvas[(x, joins[child])] = "x"
        row = joins[child]
        for (above, _), (newcomer, _) in pairwise(pairs[1:]):
            _put(canvas, x + 1, row, "+/")
            canvas[(x + 2, above)] = "x"
            canvas[(x + 2, newcomer)] = "\\"
            row, x = above, x + 2
        final[child] = row
        x += 1
    return x, final


def _spread(
    canvas: _Canvas,
    final: dict[int, int],
    level: dict[int, tuple[int, int]],
    x: int,
    pitch: int,
) -> tuple[int, dict[int, int]]:
    """Move paths onto rows ``pitch`` apart, keeping their order.

    Two nodes whose facing edges share a child sit 4 apart, leaving their
    join a row.  A path turns off a row before another turns onto it, so
    the channels go in dependency order: in row order no cycle forms.
    """
    order = sorted(final, key=final.__getitem__)
    dest: dict[int, int] = {}
    row, above = _TOP + 1 - pitch, None
    for node in order:
        zero, one = level[node]
        gap = pitch
        if above is not None and zero != one and zero > 1:
            up_zero, up_one = level[above]
            if up_zero != up_one and up_one == zero:
                gap = max(gap, 4)
        row = dest[node] = max(final[node], row + gap)
        above = node
    occupant = {final[node]: node for node in order}
    channels: list[int] = []
    seen: set[int] = set()

    def visit(node: int) -> None:
        if node in seen:
            return
        seen.add(node)
        held = occupant.get(dest[node])
        if held is not None and held != node:
            visit(held)
        if dest[node] != final[node]:
            channels.append(node)

    for node in order:
        visit(node)
    for node in channels:
        turn = "/" if dest[node] < final[node] else "\\"
        canvas[(x, final[node])] = canvas[(x, dest[node])] = turn
        x += 1
    return x, dest


def _chars(canvas: _Canvas) -> int:
    """Rendered length: each row to its last cell, newlines between."""
    ends: dict[int, int] = {}
    for x, y in canvas:
        ends[y] = max(ends.get(y, -1), x)
    height = max(ends) + 1
    return sum(ends.get(y, -1) + 1 for y in range(height)) + height - 1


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
