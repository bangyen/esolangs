r"""2D-Reverse template: a lookup, a decision diagram or a sum, the smallest.

Lookup: row ``$`` embeds the inputs into memory 1 heading east, ``+`` for 1 and
``.`` for 0, a ``1`` after each, leaving memory pointer 1 on a zero cell.
The pointer then writes the table into memory 2: ``2`` steps memory pointer 2, and
``+s`` makes a cell nonzero (the ``+`` on the zero cell under pointer 1, the swap
moving it).  It climbs the even rows, turning at column 0, and descends the odd
ones, turning at column 1.  A row running east wraps onto its own mirror, and one
running west starts by wrapping to the east edge.  Between two rows of either set
lies one of the other, and the ``2`` that steps pointer 2 north or south at the turn
is there, where that row steps over it.  The path leaves south, runs back over the
memory, and wraps onto an index line heading west.

On the line, ``1`` steps pointer 1 back over the inputs, and each input
the table reads has a block: ``X`` sends 1 north and 0 south, a path moves
pointer 2 on one side only, and ``x`` joins the two paths again (the input
is still under pointer 1, and ``x`` turns them the opposite ways).  The
highest inputs' paths run west over 1, 2, 4, ... cells, the lowest
inputs' run up columns of 1, 2, 4, ... cells for a 0, so pointer 2 ends
on the row's cell.  ``s`` swaps it to memory 1; ``X`` sends nonzero to a
``+`` on a fresh cell, zero straight to ``@``.  Inputs the table ignores
are embedded and stepped over but never tested; a constant table is the
input row and its bit.

Paired: a cell of memory 1 holds two rows, as a horizontal 0, 1 or 2 or a vertical
1, so a one needs no swap, and the inputs wait in memory 2.  The first input read is
reached last on the line and picks one of two lanes, each testing its own answer out
of the pair (:func:`_paired`).  Eight or nine rows hold the index line and the
decoder: a walk of many rows is cut into short ones, its input tested for each.

Quad: four rows a cell, two pairs, the first turned into the vertical by ``C``
before the second is written, ``=`` XORing a mask from memory 2; the second input
read turns the cell back on a 0 and the first picks a lane that tells the pair's
value apart (:func:`_quad`).  Raced after the others from five inputs read.

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, level d
testing input d: a row back west rewinds pointer 1 to input 0.  ``X``
sends 0 north and 1 south; a ``1`` per level steps the pointer on.  The
language is reversible, so two paths meet only on an ``x`` that tells them
apart by the cell: :func:`_merge` tags the input's spent cell first.
Edges into a constant halt where they branch.

Sum: each run of inputs of one size of weight is counted on a cell, ``CC``
between two of opposite signs, and two-row loops turn the counts into a move of
pointer 2 along the answers by sum (:mod:`.counting`; ``a < b`` on six bits
each: 1,677 cells, 2026-12-26).

Size:
    The lookup costs a ``2`` a row of the table read and a ``+s`` a 1, no line of
    it spare, its rows as wide as the longest; paired, a ``1`` and at most two
    commands for two rows; four rows, a ``1`` and at most five; a diagram a few
    columns a level and three rows a node.
    n=4 parity: 47 chars; n=10 random 1847: 1,606 chars, 1,836 cells.
    n=14 random 1847: 16,741 chars, 19,043 cells.

Decisions:
    All race on cells, then characters.
"""

from collections.abc import Callable, Iterator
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


#: What writes a cell of the first input's two answers: (0, 0), (0, -1), (+-2, 0)
#: and (+-1, 0), the sign being the row's heading.
_CODES = {"00": "", "01": "+C", "10": "++", "11": "+"}
#: The paired decoder, from the row above the index line, left of its blocks.
#: The first input's ``X``, in column 10 of the line, sends 0 down and 1 up and
#: west to column 1; each lane swaps the input back out and tests its own answer in
#: the pair.  The second tells +-1 from +-2 by adding 1 eastward, then 2 westward.
#: A lane ends on ``+`` or a blank, east: the cell there is (0, 0).
_DECODER = (
    " /+       \\",
    " s /+@    Xs2",
    "   x++\\   s",
    "  /  +x  /xs@",
    "@Xx\\s@\\+@s",
    "  \\s+@   \\+@",
)
#: Rows a vertical block may run down: its own two, and one over the decoder's.
_DEPTHS = (2, 3)


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for k, ch in enumerate(text):
        canvas[(x + k, y)] = ch


def _layout(
    truth_table: str, rank: Callable[[str], tuple[int, ...]] = grid_rank
) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n) or [0]
    lookup = _lookup(truth_table, n, used)
    area = (max(x for x, _ in lookup) + 1) * (max(y for _, y in lookup) + 1)
    raced = (
        _constant(truth_table, n),
        lookup,
        *_pairings(truth_table, n, used),
        _diagram(truth_table, n, area),
        _summed(truth_table, n, used),
        *_quads(truth_table, n, used),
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
    """The table in memory 2 and its index line.

    Even rows climb by column 0 and odd ones descend by column 1, so each turn's
    ``2`` lies in the row it crosses, which steps on over it.  The climb writes the
    east half of the memory and the descent the west, and a row of ``2`` leads back
    to the east end.
    """
    codes = ["+s" * int(bit) for bit in read_at(truth_table, used, n)]
    canvas: _Canvas = {}
    high = (len(used) - 1) // 2
    vert, horiz = used[:high], used[high:]
    wide = 1 << (len(horiz) - 1)
    rows = 2 << high
    _serpentines(canvas, _placed(codes, used, high), wide, "2")
    _put(canvas, 0, rows, "/.$")
    for i in range(n):
        canvas[(3 + 2 * i, rows)] = _INPUT
        canvas[(4 + 2 * i, rows)] = "1"
    # A single climbing row leaves the descent at the west end, not the middle.
    _put(canvas, 0, rows + 1, "\\\\" + "2" * (wide - 1 if high else 2 * wide - 1))
    line = rows + 3
    canvas[(0, line)] = "/"
    x = 4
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
                _put(canvas, x, line + m, "2.")
            _put(canvas, x, line + depth + 1, "\\/")
            x += 2
        _put(canvas, x, line, "1")
        x += 1
    # Exits: zero north to @, nonzero south to a + on a fresh cell.
    for row, text in enumerate(("@", "xs1", "1", "\\+@"), line - 1):
        _put(canvas, 1, row, text)
    return canvas


def _pairings(truth_table: str, n: int, used: list[int]) -> Iterator[_Canvas]:
    """The paired tables whose index line may be the narrowest under its memory.

    Unfolded at the square's two heights, then folded at those and one more.
    """
    square = (len(used) - 3) // 2
    for fold in (False, True):
        top = min(square + fold, (len(used) - 1) // 2)
        for high in range(max(square - 1, 1), top + 1):
            for depth in _DEPTHS:
                yield _paired(truth_table, n, used, high, depth, fold=fold)


def _paired(
    truth_table: str, n: int, used: list[int], high: int, deep: int, *, fold: bool
) -> _Canvas:
    """The table in memory 1, two rows a cell, which the first input read picks from.

    The inputs go to memory 2 before the table is written.  An ``s`` swaps one in
    for its ``X``, back out for pointer 1 to walk, and in again for the ``x``.  The
    last input read has no block on the index line: its ``X`` ends the table, and a
    0 walks the row of ``1`` between the two halves of the memory.  The paths join
    past the line's east end and turn onto it.  A vertical block runs down ``deep``
    cells at most: a longer one tests its input again.  Folded, the line is cut into
    bands no wider than the drawing above them (:func:`_bands`).
    """
    first, *rest = used
    table = read_at(truth_table, used, n)
    half = len(table) // 2
    codes = [_CODES[table[at] + table[at + half]] for at in range(half)]
    cells = _placed(codes, rest, high)
    # The climb's half is the one walked to.
    cells = cells[half // 2 :] + cells[: half // 2]
    vert, horiz = rest[:high], rest[high:]
    wide = 1 << (len(horiz) - 1)
    rows = 2 << high
    canvas: _Canvas = {}
    # Pointer 2 returns to the last input read on the descent's first row.
    _serpentines(canvas, cells, wide, "1", "2" * (n - used[-1]))
    _put(canvas, 0, rows, "/s$")
    for i in range(n):
        canvas[(3 + 3 * i, rows)] = _INPUT
        _put(canvas, 4 + 3 * i, rows, "s2")
    _put(canvas, 1, rows + 1, "Xs" + "1" * wide + "s")
    width = max(x for x, _ in canvas) + 1 if fold else None
    blocks = [_block(i, horiz, vert, deep) for i in range(first + 1, used[-1])]
    end = _bands(canvas, [*blocks, (1, {(0, 0): "1"})], rows + 3, width)
    for y, ch in enumerate("Xs/", rows + 1):
        canvas[(max(end, wide + 4), y)] = ch
    return canvas


type _Block = tuple[int, dict[tuple[int, int], str]]


def _block(i: int, horiz: list[int], vert: list[int], deep: int) -> _Block:
    """Input ``i``'s block on the index line, if read, and its ``2``: width, cells."""
    cells: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str) -> None:
        cells.update({(x + k, y): ch for k, ch in enumerate(text)})

    x = 0
    if i in horiz:
        span = 1 << horiz.index(i)
        put(x, 0, "sx" + " " * (span + 2) + "Xs")
        put(x + 1, -1, "/s" + "1" * span + "s\\")
        put(x + 1, 1, "\\" + "." * (span + 2) + "/")
        x += span + 6
    elif i in vert:
        left = 1 << vert.index(i)
        cells[(x, 0)] = "s"
        while left:
            x, depth = x + 2, min(left, deep)
            left -= depth
            put(x - 1, 0, "xX")
            put(x - 1, -1, "/\\")
            put(x - 1, 1, "ss")
            for m in range(2, depth + 2):
                put(x - 1, m, "1.")
            put(x - 1, depth + 2, "\\/")
        cells[(x + 1, 0)] = "s"
        x += 2
    cells[(x, 0)] = "2"
    return x + 1, cells


#: Race :func:`_quads` (four rows a cell) after the shipped routes.
_QUADS = True
#: What writes one pair of a quad cell heading east, and west for pair A and B.
#: ``=`` XORs the horizontal with the mask under pointer 2, (2, 0).
_EAST = {"00": "", "01": "+", "10": "=", "11": "+="}
_WEST_A = {"00": "", "01": "+", "10": "=", "11": "=+"}
_WEST_B = {"00": "", "01": "=+", "10": "=", "11": "+"}
#: The quad decoder, rows as :data:`_DECODER`'s; entry ``2`` at the line's east end.
#: The first input's ``X`` picks a lane: lane 1 (north) answers "value mod 4 in
#: {2, 3}", lane 0 (south, row 2) "value odd", each by a chain of ``x`` tests
#: whose exits swap in a known cell of memory 2: the input itself, or it minus 1.
_QUAD_DECODER = (
    "           @s\\     @s\\ @+s\\ @s\\ @+s\\ /\\",
    "         @+s\\x++++CC\\x  +\\x +\\x  +\\xs/Xs2",
    " @s\\ @s\\    \\/      \\/   \\/  \\/   \\/",
    " /\\x +\\x                             s/",
    "  \\/  \\/",
    " \\s+@",
)


def _quads(truth_table: str, n: int, used: list[int]) -> Iterator[_Canvas]:
    """The quad tables, at the heights :func:`_pairings` tries plus one."""
    if not _QUADS or len(used) < 5:
        return
    rest = len(used) - 2
    square = (rest - 2) // 2
    for fold in (False, True):
        top = min(square + 1 + fold, rest - 1)
        for high in range(max(square - 1, 1), top + 1):
            for deep in _DEPTHS:
                yield _quad(truth_table, n, used, high, deep, fold=fold)


def _quad(
    truth_table: str, n: int, used: list[int], high: int, deep: int, *, fold: bool
) -> _Canvas:
    """The table in memory 1, four rows a cell, which the first two inputs read pick.

    A cell holds two pairs: pair A (second input read 0) is written, ``C`` turns it
    into the vertical, and pair B goes in the horizontal.  A pair's four values take
    0, 1, 1 or 2 commands, ``=`` XORing the horizontal with a mask (2, 0) that the
    input row parks under pointer 2: one for the climb, one for the descent.  On the
    index line the second input's block rotates the cell when it is 0, so the chosen
    pair is in the horizontal, and the first input's ``X`` picks a lane of
    :data:`_QUAD_DECODER`.  The rest is :func:`_paired`'s.
    """
    u0, u1, *rest = used
    last = used[-1]
    table = read_at(truth_table, used, n)
    q = len(table) // 4
    pairs = [
        (table[at] + table[at + 2 * q], table[at + q] + table[at + 3 * q])
        for at in range(q)
    ]
    cells = _placed(pairs, rest, high)
    cells = cells[len(cells) // 2 :] + cells[: len(cells) // 2]
    vert, horiz = rest[:high], rest[high:]
    wide = 1 << (len(horiz) - 1)
    rows = 2 << high
    canvas: _Canvas = {}
    # Climb: pointer 2 on mask 1 (cell n+1); row 1's end moves it to mask 2 (cell
    # last); row rows-1's end steps it east onto the last input (cell last+1).
    lead, tail = "2" * (n + 1 - last), {rows - 1: "2"}
    for y in range(len(cells) // wide):
        half, down = divmod(y, 2)
        at = half * wide + down * len(cells) // 2
        west = half % 2 == 0
        row = [_quad_code(a, b, west=west) for a, b in cells[at : at + wide]]
        text = "1".join(row)[::-1] if west else "1".join(row[::-1])
        if down:
            turn = "1" + ("/" if west else "\\")
        else:
            turn = ("\\" if west else "/") + ("1" if y else "/")
        _put(canvas, 0, y, turn + lead * (y == 1) + text + tail.get(y, ""))
    _put(canvas, 0, rows, "/s$")
    x = 3
    for i in range(n):
        if i == last:
            _put(canvas, x, rows, "++s2")
            x += 4
        canvas[(x, rows)] = _INPUT
        _put(canvas, x + 1, rows, "s2")
        x += 3
    _put(canvas, x, rows, "++s")
    _put(canvas, 1, rows + 1, "Xs" + "1" * wide + "s")
    width = max(px for px, _ in canvas) + 1 if fold else None
    blocks = []
    for i in range(u0 + 1, last):
        moves = 2 if i == last - 1 else 1
        if i == u1:
            blocks.append(_rotating_block(moves))
            continue
        w, block = _block(i, horiz, vert, deep)
        if moves == 2:
            block = {**block, (w, 0): "2"}
            w += 1
        blocks.append((w, block))
    one: _Block = (1, {(0, 0): "1"})
    end = _bands(canvas, [*blocks, one], rows + 3, width, _QUAD_DECODER)
    for y, ch in enumerate("Xs/", rows + 1):
        canvas[(max(end, wide + 4), y)] = ch
    return canvas


def _quad_code(a: str, b: str, *, west: bool) -> str:
    """The commands writing pairs ``a`` and ``b`` into a cell on a row heading so."""
    first = (_WEST_A if west else _EAST)[a]
    second = (_WEST_B if west else _EAST)[b]
    return first + ("C" if first else "") + second


def _rotating_block(moves: int) -> _Block:
    """The second input's block: a 0 swaps the cell back in and turns it with ``C``."""
    cells = {
        (0, 0): "s",
        (1, 0): "x",
        (5, 0): "X",
        (6, 0): "s",
        (1, -1): "/",
        (5, -1): "\\",
        (1, 1): "\\",
        (2, 1): "s",
        (3, 1): "C",
        (4, 1): "s",
        (5, 1): "/",
    }
    cells.update({(7 + k, 0): "2" for k in range(moves)})
    return 7 + moves, cells


def _bands(
    canvas: _Canvas,
    blocks: list[_Block],
    line: int,
    width: int | None,
    decoder: tuple[str, ...] | None = None,
) -> int:
    """Draw the index line from row ``line``; return its east end's column.

    The decoder's band takes blocks eastward while they fit in ``width``, then the
    band above it, and so on (one band if ``width`` is None).  The pointer runs
    west: ``/`` in column 0 turns it south to the next band's line, and ``/`` there
    turns it west, wrapping to the east edge and walking blanks to the first block.
    """
    decoder = decoder or _DECODER
    bands: list[list[_Block]] = [[]]
    x = len(decoder[1])
    for block in blocks:
        if width is not None and bands[-1] and x + block[0] > width - 1:
            bands.append([])
            x = 1
        bands[-1].append(block)
        x += block[0]
    end = 0
    for b, band in enumerate(reversed(bands)):
        last = b == len(bands) - 1
        if last:
            for y, text in enumerate(decoder, line - 1):
                canvas.update({(x, y): ch for x, ch in enumerate(text) if ch != " "})
        if b or not last:
            canvas[(0, line)] = "/"
        x, low = (len(decoder[1]), 4) if last else (1, 1)
        for w, cells in band:
            canvas.update({(x + dx, line + dy): ch for (dx, dy), ch in cells.items()})
            low = max(low, *(dy for _, dy in cells))
            x += w
        if not b:
            end = x
        line += low + 2
    return end


def _placed[T](codes: list[T], used: list[int], high: int) -> list[T]:
    """``codes``, one a setting of ``used``, in the order the memory holds them.

    The first ``high`` inputs pick the row; the first input of either half steps one
    cell, and the last one of all picks the half the climb or the descent writes.
    """
    vert, horiz = used[:high], used[high:]
    order = [*horiz[:-1], *vert, horiz[-1]]
    place = [1 << (len(used) - 1 - used.index(i)) for i in order]
    return [
        codes[sum(place[k] for k in range(len(order)) if at >> k & 1)]
        for at in range(len(codes))
    ]


def _serpentines(
    canvas: _Canvas, cells: list[str], wide: int, step: str, lead: str = ""
) -> None:
    """Two interleaved paths writing ``cells``, ``step`` moving to the next.

    ``lead`` runs on the row the descent begins with.
    """
    for y in range(len(cells) // wide):
        half, down = divmod(y, 2)
        at = half * wide + down * len(cells) // 2
        row = cells[at : at + wide]
        west = half % 2 == 0
        text = step.join(row)[::-1] if west else step.join(row[::-1])
        if down:
            turn = step + ("/" if west else "\\")
        else:
            turn = ("\\" if west else "/") + (step if y else "/")
        _put(canvas, 0, y, turn + lead * (y == 1) + text)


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
    """The squarest drawing, which the smallest need not be."""
    default = request.template_source()
    squarest = _layout(request.table, balance_score)
    return min(default, squarest, key=lambda layout: balance_score(layout.source))
