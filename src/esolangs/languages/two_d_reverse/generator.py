r"""2D-Reverse template: a table lookup or a decision diagram, the shortest.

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
first essential input is reached last on the line and picks one of two lanes,
each swapping the pair in and testing its own answer out of it
(:func:`_decode_pair`).

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, level d
testing input d: a row back west rewinds pointer 1 to input 0.  ``X``
sends 0 north and 1 south; a ``1`` per level steps the pointer on.  The
language is reversible, so two paths meet only on an ``x`` that tells them
apart by the cell: :func:`_merge` tags the input's spent cell first.
Edges into a constant halt where they branch.  The mirrored diagram
([ablations.mirrored_diagram]) tests with ``x``, 1 north: AND's live path
then stays on one row, as OR's does, instead of stepping south a level.

Count: a table symmetric in its essential inputs embeds them on one cell,
with no ``1`` between, so the cell's horizontal value is their count; an
ignored input is added to memory 2's cell between two swaps.  A staircase
heading west then tests the cell with ``X`` and takes one off it a step:
zero leaves south to ``@`` or to ``\+@`` on a row of its own, and the last
step's nonzero cell is a 1 (:func:`_counted`).  A table symmetric within
two classes of its inputs, none ignored, counts the second class on memory
2's cell and runs a staircase for it off each exit (:func:`_classed`).

Size:
    A paired lookup costs at most 1.5 chars per row of the table read, a ``2``
    and on average at most two commands per cell; one row a cell, a ``2`` and
    a ``+s`` per 1.
    n=4 parity: 65 chars; n=10 random 1847: 2,086 chars (both lookups).
    n=14 random 1847: 26,284 chars.
    A diagram costs a few columns a level and three rows a node.

Decisions:
    The four race on characters, a lookup winning ties.  The diagram
    wins on narrow tables (mod3_narrow n=8: 503 chars) and loses on
    random ones; the count takes every symmetric table tried.
    Two classes win from eight inputs (two equal classes at n=6: 331
    chars against the diagram's 267) and are not built with an ignored
    input, whose count has no cell left.
"""

from collections import Counter
from itertools import pairwise, product

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.two_d_reverse.descriptor import PAIR, TEMPLATE_CHAR

type _Canvas = dict[tuple[int, int], str | InputSlot]
type _Edges = dict[int, list[tuple[int, int | None]]]
_INPUT = InputSlot(1, PAIR)
#: Diagram rows start under the input row and the rewind row.
_TOP = 2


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


#: What writes a cell of no, one or either kind of nonzero value: (0, 0),
#: (+-1, 0), (0, -1) and (+-2, 0), the sign being the row's heading.
_CODES = ("", "+s", "+Cs", "++s")


def _pairing(pairs: Counter[str]) -> tuple[dict[str, str], dict[str, str], bool]:
    """Code each pair of answers; return the codes, the six ends and the swap.

    Lane one tells the horizontally zero codes from the rest, lane two each
    of those in two, so the codes are free up to three polarities and
    ``swap``, which trades the lanes: the two commonest pairs take the
    cheapest codes.
    """
    choices = []
    for swap, *polarity in product((False, True), "01", "01", "01"):
        low, zero, unit = polarity
        not_low, not_zero, not_unit = ("10"[int(bit)] for bit in polarity)
        answers = (low + zero, not_low + unit, low + not_zero, not_low + not_unit)
        ends = dict(
            zip("ABCDEF", (low, not_low, not_zero, unit, not_unit, zero), strict=True)
        )
        codes = {
            pair[::-1] if swap else pair: code
            for pair, code in zip(answers, _CODES, strict=True)
        }
        choices.append((codes, ends, swap))
    return min(
        choices,
        key=lambda choice: sum(len(choice[0][pair]) * k for pair, k in pairs.items()),
    )


#: The paired decoder, from the row above the index line, left of its blocks.
#: The last tested input's ``X`` sends 0 down column 3 (lane one) and 1 down
#: column 1 (lane two); each swaps the pair in on a fresh cell.  Lane two tests
#: a horizontal value of +-1 by adding 1 eastward, then 2 westward.  A letter
#: is an end, east onto ``+`` or ``.``; the cell there is (0, 0).
_DECODER = (
    " / \\",
    " 1 X1",
    " s 1",
    "   s",
    "  /x1A@",
    "  1",
    "  \\B@",
    "   /D@",
    "   x++\\",
    "  /  +x",
    "/Xx1  \\D@",
    "  1\\E@",
    "  \\C@",
    "\\F@",
)


def _decode_pair(
    canvas: _Canvas, line: int, ends: dict[str, str], *, swap: bool
) -> None:
    """Draw the paired decoder at the west end of the index line."""
    for row, text in enumerate(_DECODER, line - 1):
        for x, ch in enumerate(text):
            if ch != " ":
                canvas[(x, row)] = (
                    ("+" if ends[ch] == "1" else ".") if ch in ends else ch
                )
    if swap:  # x turns a zero and a nonzero the opposite ways to X
        canvas[(3, line)] = "x"


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for k, ch in enumerate(text):
        canvas[(x + k, y)] = ch


def _column(canvas: _Canvas, x: int, y: int, text: str, step: int) -> None:
    for k, ch in enumerate(text):
        canvas[(x, y + step * k)] = ch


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


def _layout(truth_table: str) -> TemplateLayout:
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if not used:
        tail = "+@" if truth_table[0] == "1" else "@"
        inputs: list[str | InputSlot] = [_INPUT, "1"] * n
        return layout_fragments(("$", *inputs, tail), char=TEMPLATE_CHAR)
    best = _lookup(truth_table, n, used)
    size = _chars(best)
    if len(used) >= 3:
        pairs = _lookup(truth_table, n, used, paired=True)
        if _chars(pairs) < size:
            best, size = pairs, _chars(pairs)
    # Pitch 3 is smaller; 4 leaves a join row where 3 runs out of them.
    for mirror in (False, True):
        for pitch in (3, 4):
            diagram = _diagram(truth_table, n, pitch, mirror=mirror)
            if diagram is not None and _chars(diagram) < size:
                best, size = diagram, _chars(diagram)
    counts = symmetric_outputs(read_at(truth_table, used, n), len(used))
    if counts is not None:
        counted = _counted(counts, n, used)
        if _chars(counted) < size:
            best = counted
    elif len(used) == n:
        for classed in _classed(truth_table, n):
            if _chars(classed) < size:
                best, size = classed, _chars(classed)
    return _render(best)


def _counted(counts: str, n: int, used: list[int]) -> _Canvas:
    r"""The staircase answering ``counts[ones]`` for the inputs ``used``.

    Step k's ``X`` sits two columns west and a row north of the last: a
    nonzero cell turns north onto ``\`` and west over the ``+`` that takes
    one off it, a zero one turns south down a column nothing else uses
    (middle band at n=12: 3,833 -> 319 chars).
    """
    m = len(used)
    canvas: _Canvas = {}
    _put(canvas, 0, 0, "$")
    x = 1
    for i in range(n):
        if i in used:
            canvas[(x, 0)] = _INPUT
            x += 1
        else:
            # Memory 2's cell collects the ignored inputs and is not read.
            canvas[(x, 0)], canvas[(x + 1, 0)], canvas[(x + 2, 0)] = "s", _INPUT, "s"
            x += 3
    # The top step needs two columns west of its test.
    east = max(x, 2 * m + 1)
    bottom = m + 1
    canvas[(east, 0)] = "\\"
    canvas[(east, bottom)] = "/"
    exits = bottom + 1
    for k in range(m):
        a, r = east - 1 - 2 * k, bottom - k
        canvas[(a, r)] = "X"
        if counts[k] == "0":
            canvas[(a, r + 1)] = "@"
        else:
            _put(canvas, a, exits, "\\+@")
            exits += 1
        if k < m - 1:
            _put(canvas, a - 1, r - 1, "+\\")
        elif counts[m] == "1":
            canvas[(a, r - 1)] = "@"
        else:
            _put(canvas, a - 2, r - 1, "@+\\")
    return canvas


def _classed(truth_table: str, n: int) -> list[_Canvas]:
    r"""The staircases of a table symmetric within two classes of its inputs.

    None ignored: one class counts on memory 1's cell and the other, between
    swaps, on memory 2's.  :func:`_counted`'s staircase takes the first to
    zero, and exit k swaps the second in and runs a staircase of its own for
    the answers at k: ``x`` sends zero north to ``@`` or to ``\+CC@``, read
    west, and nonzero south and west over a ``+``.  Each class leads once
    (two inputs against ten at n=12: 4,453 -> 990 chars).
    """
    classes = counted_lookup(input_weights(truth_table, n))
    if classes is None or len(set(classes.weights)) != 2:
        return []
    weights, answers = classes
    high = max(weights)
    sizes = {weight: weights.count(weight) for weight in set(weights)}
    canvases = []
    for first in sizes:
        m, later = sizes[first], sizes[high + 1 - first]
        step, other = (high, 1) if first == high else (1, high)
        canvas: _Canvas = {}
        _put(canvas, 0, 0, "$")
        x = 1
        for weight in weights:
            if weight == first:
                canvas[(x, 0)] = _INPUT
                x += 1
            else:
                canvas[(x, 0)], canvas[(x + 1, 0)], canvas[(x + 2, 0)] = (
                    "s",
                    _INPUT,
                    "s",
                )
                x += 3
        # The top exit's staircase needs its columns west of it.
        east = max(x, 2 * (m + later) + 7)
        bottom = m + 1
        canvas[(east, 0)] = "\\"
        canvas[(east, bottom)] = "/"
        for k in range(m):
            a, r = east - 1 - 2 * k, bottom - k
            canvas[(a, r)] = "X"
            _put(canvas, a - 1, r - 1, "+\\")
        row = bottom + 2
        for k in range(m, -1, -1):
            a = east - 1 - 2 * k
            by = answers[k * step :: other][: later + 1]
            if "1" not in by:
                canvas[(a, 1 if k == m else bottom - k + 1)] = "@"
                continue
            if k == m:
                canvas[(a, 1)] = "/"
            if "0" not in by:
                _put(canvas, a - 4, row, "@CC+/")
                row += 1
                continue
            canvas[(a, row)] = "s"
            canvas[(a, row + 1)] = "/"
            for j in range(later):
                b, q = a - 1 - 2 * j, row + 1 + j
                canvas[(b, q)] = "x"
                if by[j] == "0":
                    canvas[(b, q - 1)] = "@"
                else:
                    _put(canvas, b - 4, q - 1, "@CC+\\")
                _put(canvas, b - 1, q + 1, "+/")
            end = a - 1 - 2 * later
            if by[later] == "0":
                canvas[(end, row + 1 + later)] = "@"
            else:
                _put(canvas, end - 3, row + 1 + later, "@CC+")
            row += later + 3
        canvases.append(canvas)
    return canvases


def _lookup(
    truth_table: str, n: int, used: list[int], *, paired: bool = False
) -> _Canvas:
    """The table in memory 2 and its index line.

    ``paired`` cells hold the two rows the first essential input picks from;
    the line reaches that input last.
    """
    first = used[0] if paired else 0
    vert, horiz, cells = _table(n, used[paired:])
    if paired:
        half = 1 << (n - 1 - first)
        answers = [
            [truth_table[i] + truth_table[i | half] for i in row] for row in cells
        ]
        codes, ends, swap = _pairing(Counter(pair for row in answers for pair in row))
        start, inputs = 5, range(first + 1, n)
    else:
        answers = [[truth_table[i] for i in row] for row in cells]
        codes = {"0": "", "1": "+s"}
        start, inputs = 3, range(n)
    stored = [[codes[answer] for answer in row] for row in answers]
    canvas: _Canvas = {}
    width = start + len(inputs) + 1
    width += sum(2 if i in vert else (1 << horiz.index(i)) + 2 for i in used[paired:])
    edge = 1 if paired else 3
    right = _write(canvas, stored, max(width, 2 * n + 2 + edge))
    line = 2 * len(stored) + 1
    # The input row, turning north into the serpentine's first row.
    _put(canvas, edge, line - 2, "$")
    for i in range(n):
        canvas[(edge + 1 + 2 * i, line - 2)] = _INPUT
        canvas[(edge + 2 + 2 * i, line - 2)] = "1"
    # The input row wraps onto the / at column 0, north into the
    # serpentine; its top row's exit wraps north from row 0 to the line.
    _put(canvas, start, line, "." * (right - start) + "\\")
    _index(canvas, inputs, vert, horiz, start, line)
    canvas[(0, line - 2)] = "/"
    if paired:
        _decode_pair(canvas, line, ends, swap=swap)
    else:
        _put(canvas, 0, line, "Xs1")
        # Exits: nonzero north to a + on a fresh cell, zero south to @.
        canvas[(0, line - 1)] = "1"
        _put(canvas, 1, line - 2, "+@")
        canvas[(0, line + 1)] = "@"
    return canvas


def _diagram(
    truth_table: str, n: int, pitch: int, *, mirror: bool = False
) -> _Canvas | None:
    """The quasi-reduced diagram flowing east, or None if a join lacks a row.

    Level d's nodes sit on rows ``pitch`` or more apart, pointer 1 on input
    d: ``X`` turns 0 north and 1 south onto the edge rows beside the node,
    or with ``mirror`` ``x``, which reads the horizontal bit alone, turns
    1 north and 0 south.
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
    d = 0
    while True:
        edges, wide = _branch(canvas, levels[d], rows, x, pitch, mirror=mirror)
        if not edges:  # at the last level, if not above it
            return canvas
        joins = _join_rows(edges)
        if joins is None:
            return None
        x, final = _merge(canvas, edges, joins, x + 2 + wide)
        for row in final.values():
            canvas[(x, row)] = "1"
        d += 1
        x, rows = _spread(canvas, final, levels[d], x + 1, pitch)


def _branch(
    canvas: _Canvas,
    level: dict[int, tuple[int, int]],
    rows: dict[int, int],
    b: int,
    pitch: int,
    *,
    mirror: bool = False,
) -> tuple[_Edges, bool]:
    """Branch column ``b``; return each child's (row, bit) edges.

    An edge into a constant halts at once: ``@`` when the input's cell
    already holds the answer, ``s`` zeroing it from untouched memory 2, or
    ``+`` heading east.  ``wide`` is set when a halt needs two more columns.
    Each edge keeps its true bit, so mirrored halts and merges hold too.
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
        canvas[(b, r)] = "x" if mirror else "X"
        north, south = (1, 0) if mirror else (0, 1)
        sides = ((r - 1, north, "/"), (r + 1, south, "\\"))
        for row, bit, turn in sides:
            child = one if bit else zero
            if child == bit:
                canvas[(b, row)] = "@"
            elif child > 1:
                canvas[(b, row)] = turn
                edges.setdefault(child, []).append((row, bit))
            elif bit and pitch > 3 and not mirror:  # room below for the halt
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
