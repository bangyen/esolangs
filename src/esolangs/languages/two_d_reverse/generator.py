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
on the row's cell.  Inputs the table ignores are embedded and stepped over
but never tested; a constant table is the input row, run back
(:func:`_constant`).

Cleanup (two final dumps, docs/limitations.md): every route ends on loops
(Bennett's trick).  Each exit brings the answer onto a cell no command has
touched, and a loop through ``X`` on it marks it by the answer and turns the
pointer back the way it came.  Run backward every command undoes itself: ``+``
heading west takes off what it added heading east, ``1`` and ``2`` step back,
``s`` and ``=`` are their own inverses, ``C`` turns the other way, a mirror
sends a reversed path back along itself, and ``X`` and ``x`` read the same cell
both ways, the mark being on no cell they read.  So the run returns to ``$``
with both memories zero but the mark, and west of ``$`` a route of its own
turns the mark into the answer on (-1, 0) of memory 1, both pointers there and
heading west: every row of one answer, whatever the table, ends in one dump
(docs/limitations.md).  Routes whose last row runs east turn back west
(:func:`_turned`).  The lookup's loop sits under the drawing
(:data:`_CLEANUP`); the paired and quad decoders end every exit on one; the
diagram's two last paths and the sum's two answers each have one.

Paired: a cell of memory 1 holds two rows, as a horizontal 0, 1 or 2 or a vertical
1, so a one needs no swap, and the inputs wait in memory 2.  The first input read is
reached last on the line and picks one of two lanes, each testing its own answer out
of the pair (:data:`_DECODER`).  Nine or ten rows hold the index line and the
decoder: a walk of many rows is cut into short ones, its input tested for each.

Quad: four rows a cell, two pairs, the first turned into the vertical by ``C``
before the second is written, ``=`` XORing a mask from memory 2; the second input
read turns the cell back on a 0 and the first picks a lane that tells the pair's
value apart (:data:`_QUAD_DECODER`).  Raced after the others from five inputs read.

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, level d
testing input d: a row back west rewinds pointer 1 to input 0.  ``X``
sends 0 north and 1 south; a ``1`` per level steps the pointer on.  The
language is reversible, so two paths meet only on an ``x`` that tells them
apart by the cell: :func:`_merge` tags the input's spent cell first.
Constants run on to the last level, which two paths leave.

Sum: each run of inputs of one size of weight is counted on a cell, ``CC``
between two of opposite signs, and two-row loops turn the counts into a move of
pointer 2 along the answers by sum (:mod:`.counting`; ``a < b`` on six bits
each: 2,430 cells, 2026-12-30).

Size:
    The lookup costs a ``2`` a row of the table read and a ``+s`` a 1, no line of
    it spare, its rows as wide as the longest; paired, a ``1`` and at most two
    commands for two rows; four rows, a ``1`` and at most five; a diagram a few
    columns a level and three rows a node.  The cleanup costs a row and a
    decoder of 7 rows (paired 27 columns, quad 39); the sum's three or four rows
    under its last; the diagram's two loops, a column and a row; the lookup's
    five rows.
    n=4 parity: 105 chars; n=10 random 1847: 1,690 chars, 1,972 cells.
    n=14 random 1847: 16,864 chars, 19,317 cells.

Decisions:
    All race on cells, then characters.
    Every route cleans up (two final dumps).  Candidates, a fixed list, each
    raced where it is correct: the cleaned lookup alone (2.3 to 2.7 times
    main's cells on random tables, up to 269 times on the benchmark tables);
    a constant route of its own (24 cells at n=1, the lookup 132); the paired
    and quad decoders redrawn, every exit on a loop (random tables 1.247,
    1.052, 1.022, 1.019 times main's cells at n=8, 10, 12, 14; the old
    decoders halt on six @ with pointer 1 where each lane left it); the
    diagram with constants run on to the last level; the sum with the loop
    east of the last row (12 tables 1.464, 1.383, 1.361 times main at n=8,
    10, 12) or under it, an X telling the answers apart (1.436, 1.374,
    1.341), which ships.
"""

from collections.abc import Callable, Iterator
from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.wrap import balance_score
from esolangs.languages.two_d_reverse.counting import summed_fresh, summed_rows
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
#: The line enters heading west on the ``2`` at its east end: ``2`` and ``s``
#: bring the first input in, and its ``X`` sends 0 south (lane 0) and 1 north
#: (lane 1).  Each lane swaps the input back out and steps pointer 2 west onto
#: the fresh cell (-1, 0) (``2`` heading west), then tests the pair: lane 0 by
#: one ``x`` (a nonzero horizontal is 1), lane 1 by ``X`` (zero is 0), ``x``
#: ((0, -1) is 1), then ``+`` eastward and ``x`` (-1 is 1), ``CC++CC`` (2 off:
#: negated, 2 added, negated) and ``x`` (1 is 1), the rest 0.  Every exit
#: drops to the bottom rows: ``s`` swaps the zero cell (-1, 0) in, and on
#: ``X`` a loop marks it (1, 0) for 0, (2, 0) for 1, and turns the run back
#: (:func:`_cleaned`).
_DECODER = (
    "        /CC++CC\\ /    2s\\",
    "    /+  x    / x\\       Xs2",
    " /  x                   s",
    " X               /    /2/",
    " s  s   s    s  s   /sxs\\",
    "/X\\/X \\/X \\ /X\\/X \\/X \\/X\\",
    "\\+/\\++/\\++/ \\+/\\++/\\++/\\+/",
)
#: Rows a vertical block may run down: its own two, and one over the decoder's.
_DEPTHS = (2, 3)


#: Under the drawing: column 4 brings the line south onto ``x``, the cell under
#: pointer 1, (-1, 0), still zero, and turns it east.  ``s`` swaps the row's
#: answer in, ``x`` tells 0 (south) from either sign of 1 (north, where ``s``
#: swaps it back and ``+`` marks it), ``X`` joins the two, and ``+`` marks
#: either: the cell ends (1 + answer, 0) and memory 2 as it was.  The path
#: comes back to ``x`` from the west, now ``/``, and turns north: the run goes
#: back to ``$``, undoing every command, and on west, round the corner of the
#: first two rows and down column 1 to the top-left corner here, where ``1``
#: and ``+`` leave pointer 1 on (-1, 0) at (answer, 0); ``2`` steps pointer 2
#: there too, and the row wraps to the ``@`` on the east edge.
_CLEANUP = (
    " \\ \\  /+\\",
    "2+1/  s",
    "/   xsx X+\\",
    "      \\ /",
    "\\         /",
)


def _put(canvas: _Canvas, x: int, y: int, text: str) -> int:
    for k, ch in enumerate(text):
        canvas[(x + k, y)] = ch
    return len(text)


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
    """The input row and its bit, for a table of one answer.

    Past the inputs, ``X`` on the fresh cell (n, 0) sends the pointer round a
    loop that marks the cell (0, -1) and back west over the row, undoing it;
    west of ``$`` a row under the loop walks to the mark and turns it into the
    answer.
    """
    if len(set(truth_table)) > 1:
        return None
    east = 2 * n + 2
    final = "\\" + "1" * n + "C" + "+" * (1 + int(truth_table[0])) + "@"
    rows = [
        " " * east + "/\\",
        "/$" + "?1" * n + "X+",
        final.ljust(east) + "\\/" if len(final) <= east else " " * east + "\\/",
    ]
    if len(final) > east:
        rows.append(final)
    return _turned(_drawn(rows), n)


def _summed(truth_table: str, n: int, used: list[int]) -> _Canvas | None:
    """The program answering by a sum of the inputs read, if a few sums decide."""
    summed = used and signed_sum(read_at(truth_table, used, n), len(used))
    if not summed:
        return None
    placed = [0] * n
    for i, weight in zip(used, summed.weights, strict=True):
        placed[i] = weight
    return _turned(_drawn(summed_rows(placed, summed.outputs)), summed_fresh(placed))


def _turned(canvas: _Canvas, k: int) -> _Canvas:
    """End an eastward last row as the lookup does: the answer on (-1, 0), heading west.

    The answer is on (k, 0) of memory 1 at the ``@``, which turns south onto a
    new row under it, run west: ``2s`` parks the answer on (-1, 0) of memory 2,
    ``1`` k + 1 times and ``s`` bring it back to pointer 1 there, so every route
    halts on one dump per answer, whatever the table.  The walk wraps past
    column 0, which it leaves blank: the sum's run back climbs it.  It widens
    the grid only for the constant and the sum, which run east into column 0
    on a wrap or never wrap; the diagram wraps west onto its east edge, so it
    leaves the walk room.
    """
    ((x, y),) = (cell for cell, ch in canvas.items() if ch == "@")
    walk = "2s" + "1" * (k + 1) + "s@"
    width = max(max(cx for cx, _ in canvas) + 1, len(walk) + 2)
    canvas[(x, y)] = "\\"
    canvas[(x, y + 1)] = "/"
    cols = (c % width for c in range(x - 1, x - width, -1))
    canvas.update(zip(((c, y + 1) for c in cols if c), walk, strict=False))
    return canvas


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
    # Pointer 1 steps onto the fresh cell (-1, 0), and the line turns south.
    _put(canvas, 4, line, "/1")
    x = 6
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
    bottom = max(y for _, y in canvas) + 1
    for row, text in enumerate(_CLEANUP, bottom):
        canvas.update({(x, row): ch for x, ch in enumerate(text) if ch != " "})
    # Past the ``2`` the final row wraps to the east edge, where it halts.
    canvas[(max(x for x, _ in canvas), bottom + 1)] = "@"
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

    The inputs go to memory 2 before the table is written, those before the first
    read staying in memory 1, so the decoder's mark is fresh.  An ``s`` swaps one in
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
    x = 3
    for i in range(n):
        canvas[(x, rows)] = _INPUT
        # An input before the first read stays in memory 1, so pointer 2's
        # cell west of the first read is fresh for the decoder's mark.
        x += _put(canvas, x + 1, rows, "1" if i < first else "s2") + 1
    _put(canvas, 1, rows + 1, "Xs" + "1" * wide + "s")
    width = max(x for x, _ in canvas) + 1 if fold else None
    blocks = [_block(i, horiz, vert, deep) for i in range(first + 1, used[-1])]
    end = _bands(canvas, [*blocks, (1, {(0, 0): "1"})], rows + 3, width)
    for y, ch in enumerate("Xs/", rows + 1):
        canvas[(max(end, wide + 4), y)] = ch
    return _cleaned(canvas, rows)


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
#: The quad decoder, rows as :data:`_DECODER`'s and entered the same way.  The
#: chosen pair's value is in the horizontal, -2 to 3.  Lane 1 (first input 1)
#: answers "value odd": west on the top row, down column 1 and east along row 3,
#: ``x`` tells 0, then 1 is added (-1 tells), 1 (-2), ``CC+++`` negates and adds 3
#: (1), 1 (2), and the rest is 3, each test a step up and back down.  Lane 0
#: answers "value in {-2, -1, 2, 3}": west along row 4, ``x`` tells 0, then
#: ``+`` westward takes 1 (1 tells) and the rest is 1.  Lane 1's exits drop to
#: loops as the paired decoder's, lane 0's rise to ``x`` loops above.
_QUAD_DECODER = (
    " /                                2s\\",
    "                          /++\\/+\\/+\\Xs2",
    "  /+\\/+ \\/CC+++\\/+ \\/  \\  \\x /\\x/\\x/s",
    " \\x \\x  \\x     \\x  \\x      s   s  s",
    "  s  s   s      s   s  s       x\\ x2/",
    " /X\\/X \\/X\\    /X \\/X\\/X \\ \\   /\\+/",
    " \\+/\\++/\\+/    \\++/\\+/\\++/",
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
        x += _put(canvas, x + 1, rows, "1" if i < u0 else "s2") + 1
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
    return _cleaned(canvas, rows)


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


#: The paired and quad drawings' last row, read west from the east edge: pointer 2
#: onto the mark, ``s`` swaps it to (0, 0) of memory 1, ``+`` heading west
#: takes (1, 0) to 0 and (2, 0) to 1, and ``s1s`` moves it to (-1, 0).
_FINAL = "@s1s+s2"


def _cleaned(canvas: _Canvas, rows: int) -> _Canvas:
    """Open a row under the input row ``rows`` for the run back's way out.

    Each exit's loop marks (-1, 0) of memory 2 and turns the run back to ``$``,
    undoing every command; west of ``$`` the input row's ``/`` turns south onto
    the new row's ``/``, which wraps the pointer to :data:`_FINAL` at the east
    edge.  The paths crossing the row only cross it.
    """
    moved = {(x, y + (y > rows)): ch for (x, y), ch in canvas.items()}
    east = max(x for x, _ in moved)
    moved[(0, rows + 1)] = "/"
    moved.update({(east - k, rows + 1): ch for k, ch in enumerate(reversed(_FINAL))})
    return moved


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
    d: ``X`` turns 0 north and 1 south onto the edge rows beside the node.  The
    constants run on to the last level like any node, so two paths leave it
    east, one an answer, with pointer 1 on the fresh cell (n, 0): a loop on each
    (:func:`_reflect`) marks it (0, answer - 2) and turns the run back.  West of
    ``$`` the pointer wraps to the east edge, where ``/`` takes it down a column
    of its own to the bottom row; ``1`` n times and ``C++`` there leave the
    answer on (n, 0), and :func:`_turned` takes it to (-1, 0).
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
    final: dict[int, int] = {}
    for d in range(n):
        edges = _branch(canvas, levels[d], rows, x)
        joins = _join_rows(edges)
        if joins is None:
            return None
        x, final = _merge(canvas, edges, joins, x + 2)
        for row in final.values():
            canvas[(x, row)] = "1"
        x += 1
        if d < n - 1:
            x, rows = _spread(canvas, final, levels[d + 1], x)
        if x * (max(y for _, y in canvas) + 1) > most:
            return None
    (top, high), (low, deep) = sorted((row, answer) for answer, row in final.items())
    if low < top + 5:  # the loops take rows top - 2 to top + 1 and on
        canvas[(x, low)] = canvas[(x, top + 5)] = "\\"
        low = top + 5
        x += 1
    if not (_reflect(canvas, x, top, high) and _reflect(canvas, x, low, deep)):
        return None
    # East of everything, and of the bottom row's walk.
    east = max(x + 2, n + 6, max(cx for cx, _ in canvas) + 1)
    bottom = max(cy for _, cy in canvas) + 1
    canvas[(east, 0)] = "/"
    canvas[(east, bottom)] = "\\"
    _put(canvas, 0, bottom, "1" * n + "C++@")
    return _turned(canvas, n)


def _reflect(canvas: _Canvas, c: int, y: int, answer: int) -> bool:
    """Draw a loop from ``X`` at (c, y), entered east on a zero cell; False if taken.

    ``X`` turns the path north, round and down a column of 2 - answer ``+``
    heading south, and back north into ``X``, which turns it west: the cell
    ends (0, answer - 2).
    """
    k = 2 - answer
    cells = {(c, y): "X", (c, y - k): "/", (c + 1, y - k): "\\"}
    cells |= {(c + 1, y + 1): "/", (c, y + 1): "\\"}
    cells |= {(c + 1, y - i): "+" for i in range(k)}
    if any(cell in canvas for cell in cells):
        return False
    canvas.update(cells)
    return True


def _branch(
    canvas: _Canvas,
    level: dict[int, tuple[int, int]],
    rows: dict[int, int],
    b: int,
) -> _Edges:
    """Branch column ``b``; return each child's (row, bit) edges.

    A node whose input is ignored, a constant among them, runs straight on.
    """
    edges: _Edges = {}
    for node, (zero, one) in level.items():
        r = rows[node]
        if zero == one:  # the input is ignored: no test, bit unknown
            edges.setdefault(zero, []).append((r, None))
            continue
        canvas[(b, r)] = "X"
        for row, bit, child, turn in ((r - 1, 0, zero, "/"), (r + 1, 1, one, "\\")):
            canvas[(b, row)] = turn
            edges.setdefault(child, []).append((row, bit))
    return edges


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
        if above is not None and zero != one:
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
