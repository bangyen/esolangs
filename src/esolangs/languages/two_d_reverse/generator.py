r"""2D-Reverse template: a lookup, a decision diagram or a sum, the smallest.

Lookup: row ``$`` embeds the inputs into memory 1 heading east, ``+`` for 1 and
``.`` for 0, a ``1`` after each, leaving memory pointer 1 on a zero cell.
The pointer then climbs a serpentine that writes the table into memory 2,
a memory row per program row: ``2`` steps memory pointer 2, and ``+s``
makes a cell nonzero (the ``+`` on the zero cell under pointer 1, the swap
moving it).  Every turn is at column 0, its ``2`` stepping pointer 2
north: a row running east wraps onto its own ``/``, one running west
starts by wrapping to the east edge, so no row is padded.  The top row
exits north at the east edge and wraps to an index line below, heading
west.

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

Paired: a cell holds two rows, as a horizontal 0, 1 or 2 or a vertical 1.  The
first input read is reached last on the line and picks one of two lanes, each
swapping the pair in and testing its own answer out of it (:func:`_paired`).

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, level d
testing input d: a row back west rewinds pointer 1 to input 0.  ``X``
sends 0 north and 1 south; a ``1`` per level steps the pointer on.  The
language is reversible, so two paths meet only on an ``x`` that tells them
apart by the cell: :func:`_merge` tags the input's spent cell first.
Edges into a constant halt where they branch.

Sum: each run of inputs of one size of weight is counted on a cell, ``CC``
between two of opposite signs, and two-row loops turn the counts into a move of
pointer 2 along the answers by sum (:mod:`.counting`; ``a < b`` on six bits
each: 1,677 cells).

Size:
    The lookup costs a ``2`` a row of the table read and a ``+s`` a 1, its rows
    as wide as the longest; paired, a ``2`` and at most three commands for two
    rows; a diagram a few columns a level and three rows a node.
    n=4 parity: 47 chars; n=10 random 1847: 2,589 chars, 6,020 cells.
    n=14 random 1847: 26,578 chars, 66,483 cells.

Decisions:
    All race on cells, then characters.
"""

from collections.abc import Callable
from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.two_d_reverse.counting import summed_rows
from esolangs.languages.two_d_reverse.descriptor import PAIR, TEMPLATE_CHAR

type _Canvas = dict[tuple[int, int], str | InputSlot]
type _Edges = dict[int, list[tuple[int, int | None]]]
_INPUT = InputSlot(1, PAIR)
#: Diagram rows start under the input row and the rewind row.
_TOP = 2
#: Rows from a diagram's node to the next: its own and its two edges'.
_PITCH = 3


def _table(n: int, used: list[int]) -> tuple[list[int], list[int], list[list[int]]]:
    """Vertical and horizontal inputs and the table row per memory cell.

    Cell ``[r][c]`` sits ``c`` west of the table's east column and ``r``
    rows up; a horizontal input j moves pointer 2 west 2^j for a 1, a
    vertical input j moves it south 2^j for a 0.
    """
    # Within 1.4% of the best b on random tables at n = 4..12 (453 against
    # 447 at n = 6, the best elsewhere).
    b = max(1, (len(used) - 2) // 2)
    vert, horiz = used[:b], used[b:]
    cells = [
        [
            sum((r >> j & 1) << (n - 1 - i) for j, i in enumerate(vert))
            + sum((c >> j & 1) << (n - 1 - i) for j, i in enumerate(horiz))
            for c in range(1 << len(horiz))
        ]
        for r in range(1 << b)
    ]
    return vert, horiz, cells


#: What writes a cell of the first input's two answers: (0, 0), (0, -1), (+-2, 0)
#: and (+-1, 0), the sign being the row's heading.
_CODES = {"00": "", "01": "+Cs", "10": "++s", "11": "+s"}
#: The paired decoder, from the row above the index line, left of its blocks.
#: The last tested input's ``X`` sends 0 down column 3 and 1 down column 1; each
#: lane swaps the pair in on a fresh cell and tests its own answer out of it.  The
#: second tells +-1 from +-2 by adding 1 eastward, then 2 westward.  A lane ends on
#: ``+`` or ``.``, east: the cell there is (0, 0).
_DECODER = (
    " / \\",
    " 1 X1",
    " s 1",
    "   s",
    "  /x1.@",
    "  1",
    "  \\+@",
    "   /+@",
    "   x++\\",
    "  /  +x",
    "/Xx1  \\+@",
    "  1\\.@",
    "  \\+@",
    "\\.@",
)


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for k, ch in enumerate(text):
        canvas[(x + k, y)] = ch


def _write(canvas: _Canvas, stored: list[list[str]], width: int) -> int:
    """Write the serpentine (rows 0..2B-2); return the top row's exit column.

    Every turn is at column 0: a row running east wraps onto its own ``/``
    and one running west starts by wrapping to the east edge, so a turn
    row holds just its ``2`` and no row is padded.  The top row runs east
    to the exit column instead, past every other row.
    """
    rows = []
    for r, codes in enumerate(stored):
        # Even memory rows run west from the east column, odd ones back east.
        rows.append("2".join(codes if r % 2 == 0 else codes[::-1]))
    count = len(stored)
    right = max(max(map(len, rows)) + 1, width)
    for r, seq in enumerate(rows):
        y = 2 * count - 2 - 2 * r
        if r % 2 == 0:
            _put(canvas, 0, y, "\\" + seq[::-1])
        else:
            _put(canvas, 0, y, "/" + seq)
        if r < count - 1:
            canvas[(0, y - 1)] = "2"
    # The row count is even, so the top row runs east.
    _put(canvas, 1 + len(rows[-1]), 0, "." * (right - len(rows[-1])) + "/")
    return right + 1


def _index(
    canvas: _Canvas, inputs: range, vert: list[int], horiz: list[int], x: int, line: int
) -> None:
    """The blocks of ``inputs`` on the index line, left to right from ``x``."""
    for i in inputs:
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


def _layout(
    truth_table: str, rank: Callable[[str], tuple[int, ...]] = grid_rank
) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    lookup = _lookup(truth_table, n, used)
    area = (max(x for x, _ in lookup) + 1) * (max(y for _, y in lookup) + 1)
    raced = (
        _constant(truth_table, n),
        lookup,
        _paired(truth_table, n, used),
        _diagram(truth_table, n, area),
        _summed(truth_table, n, used),
    )
    layouts = (_render(canvas) for canvas in raced if canvas is not None)
    return min(layouts, key=lambda layout: rank(layout.source))


def _constant(truth_table: str, n: int) -> _Canvas | None:
    """The input row and its bit, for a table of one answer."""
    if len(set(truth_table)) > 1:
        return None
    return _drawn(["$" + "?1" * n + "+" * int(truth_table[0]) + "@"])


def _summed(truth_table: str, n: int, used: list[int]) -> _Canvas | None:
    """The program answering by a sum of the inputs read, if a few sums decide."""
    summed = used and signed_sum(read_at(truth_table, used, n), len(used))
    if not summed:
        return None
    placed = [0] * n
    for i, weight in zip(used, summed.weights, strict=True):
        placed[i] = weight
    return _drawn(summed_rows(placed, summed.outputs))


def _drawn(rows: list[str]) -> _Canvas:
    return {
        (x, y): _INPUT if ch == TEMPLATE_CHAR else ch
        for y, row in enumerate(rows)
        for x, ch in enumerate(row)
        if ch != " "
    }


def _lookup(truth_table: str, n: int, used: list[int]) -> _Canvas:
    """The table in memory 2 and its index line."""
    vert, horiz, cells = _table(n, used)
    stored = [["+s" * int(truth_table[i]) for i in row] for row in cells]
    canvas, line = _stored(stored, n, 3, range(n), vert, horiz)
    # Exits: nonzero north to a + on a fresh cell, zero south to @.
    _put(canvas, 1, line - 2, "+@")
    canvas[(0, line - 1)] = "1"
    _put(canvas, 0, line, "Xs1")
    canvas[(0, line + 1)] = "@"
    return canvas


def _paired(truth_table: str, n: int, used: list[int]) -> _Canvas | None:
    """The lookup with two rows a cell, which the first input read picks from.

    The line reaches that input last.
    """
    if len(used) < 3:
        return None
    first, *rest = used
    half = 1 << (n - 1 - first)
    vert, horiz, cells = _table(n, rest)
    stored = [
        [_CODES[truth_table[i] + truth_table[i | half]] for i in r] for r in cells
    ]
    canvas, line = _stored(stored, n, 5, range(first + 1, n), vert, horiz)
    for y, text in enumerate(_DECODER, line - 1):
        canvas.update({(x, y): ch for x, ch in enumerate(text) if ch != " "})
    return canvas


def _stored(
    stored: list[list[str]],
    n: int,
    start: int,
    inputs: range,
    vert: list[int],
    horiz: list[int],
) -> tuple[_Canvas, int]:
    """Draw the cells, the input row, and the index line from column ``start``.

    Return its row too.
    """
    canvas: _Canvas = {}
    width = start + len(inputs) + 2 * (len(vert) + len(horiz)) + (1 << len(horiz))
    edge = 3 if start == 3 else 1
    right = _write(canvas, stored, max(width, 2 * n + 2 + edge))
    line = 2 * len(stored) + 1
    # The input row wraps onto the / at column 0, turning north into the
    # serpentine's first row; its top row's exit wraps north from row 0 to the line.
    canvas[(0, line - 2)] = "/"
    _put(canvas, edge, line - 2, "$")
    for i in range(n):
        canvas[(edge + 1 + 2 * i, line - 2)] = _INPUT
        canvas[(edge + 2 + 2 * i, line - 2)] = "1"
    _put(canvas, start, line, "." * (right - start) + "\\")
    _index(canvas, inputs, vert, horiz, start, line)
    return canvas, line


def _diagram(truth_table: str, n: int, most: int) -> _Canvas | None:
    """The quasi-reduced diagram flowing east.

    Level d's nodes sit on rows ``_PITCH`` or more apart, pointer 1 on input
    d: ``X`` turns 0 north and 1 south onto the edge rows beside the node.
    None if a join lacks a row, for a constant, which has no test, or past ``most``
    cells: drawn in full, random tables took 7.4 times the work for two inputs more.
    """
    ids = subtree_ids(truth_table)
    if ids[0][0] < 2:
        return None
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
    d = 0
    while True:
        edges, wide = _branch(canvas, levels[d], rows, x)
        if not edges:  # at the last level, if not above it
            return canvas
        joins = _join_rows(edges)
        if joins is None:
            return None
        x, final = _merge(canvas, edges, joins, x + 2 + wide)
        for row in final.values():
            canvas[(x, row)] = "1"
        d += 1
        x, rows = _spread(canvas, final, levels[d], x + 1)
        if x * (max(rows.values()) + 1) > most:
            return None


def _branch(
    canvas: _Canvas,
    level: dict[int, tuple[int, int]],
    rows: dict[int, int],
    b: int,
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
) -> tuple[int, dict[int, int]]:
    """Move paths onto rows ``_PITCH`` apart, keeping their order.

    Two nodes whose facing edges share a child sit 4 apart, leaving their
    join a row.  A path turns off a row before another turns onto it, so
    the channels go in dependency order: in row order no cycle forms.
    """
    order = sorted(final, key=final.__getitem__)
    dest: dict[int, int] = {}
    row, above = _TOP + 1 - _PITCH, None
    for node in order:
        zero, one = level[node]
        gap = _PITCH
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
    """The squarest drawing: a paired lookup is smaller but 46 x 407 at n=12."""
    default = request.template_source()
    squarest = _layout(request.table, balance_score)
    return min(default, squarest, key=lambda layout: balance_score(layout.source))
