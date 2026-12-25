"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

A read takes two rows.  The table's complement is written one cell an index,
the index 0 cell last, parking the pointer just above it: row 0 writes the first
half and turns down, and row 1 writes the rest leftward and wraps round into the
detours, which are laid out turned 180 degrees.  Each input with
weight ``w`` then writes its bit and tests it; a 1 turns into the other
row, which runs back, moves the pointer ``w`` cells down, and turns back
just before the test, now reading 0.  The pointer ends one cell
above its table cell, so the scratch it wrote never covers the cell read.

The last ``?`` reads the complement: a 1 turns onto a ``0`` and loops in
that column; a 0 passes into a ``?1?`` over ``?1?`` square, which it
enters by writing 1.  Either loop keeps the pointer still, on the answer.
Every cell is written before it is read, so the answers do not depend on
the tape's unstated starting value.

The weights are those of a sum of either sign that decides the table (n=12
majority 284 cells), or of the row number (:func:`_whole`; random n=8 0.87 of the
rest).  A long table is read in pages (:func:`_paged`): inputs pick
the one page of rows that is marked on cells set to the first input, three cells
to four rows, and the others weigh their places in it (n=12 random 171,720 ->
7,290 cells).

A decision tree folded square (:func:`_tree`) serves small tables, and balances
the rows.

A walk's state is a row of the grid (:mod:`.walk`; n=12 two adjacent ones
480 cells).

Size:
    O(T) cells: 112 at n=4 parity, 2,726 at n=10 random 1847; n=4 parity: 110 chars.
"""

from collections.abc import Sequence
from itertools import count, pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.token_balance import rendered_side
from esolangs.languages.vertical_bar.descriptor import PAIR
from esolangs.languages.vertical_bar.walk import grid_walk

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layout(truth_table: str) -> TemplateLayout:
    """Return the tree, a read or the walk, whichever covers the least area."""
    n = _validate_truth_table(truth_table)
    drawn = [_tree(truth_table), _whole(truth_table, n)]
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    if (summed := signed_sum(table, len(used))) is not None:
        weights = [0] * n
        for i, weight in zip(used, summed.weights, strict=True):
            weights[i] = weight
        drawn.append(_drawn(weights, summed.outputs))
    if (paged := _paged(table, used, n)) is not None:
        drawn.append(paged)
    if (walk := grid_walk(truth_table, n, _INPUT)) is not None:
        drawn.append(layout_fragments(walk))
    return min(drawn, key=lambda layout: grid_rank(layout.source))


#: Top-row code and, under it, its row-0 columns.
type _Part = tuple[list[TemplateToken], list[str]]


def _detour(test: TemplateToken, body: str) -> _Part:
    """Test ``test``'s cell and, on a 1, run ``body`` in the other row.

    ``body`` is any code of odd length, free of turns, that ends ``0``,
    ``>1``: the return path steps back onto the 0 and passes the test.
    """
    pad = "><" * ((len(body) - 1) // 2)
    return [test, ">0?<" + pad + "?"], ["   ?" + body[::-1] + "?"]


def _reads(weights: Sequence[int]) -> _Part:
    """Read the inputs, the last first: rotated, the slots read left to right."""
    top: list[TemplateToken] = []
    bottom = []
    for weight in reversed(weights):
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top += [_INPUT, "0"]
            bottom.append("  ")
            continue
        # Down ``weight``, clear the landing cell, and set the one above for
        # the two turns back.  An odd body gets a ``?`` that reads the cleared
        # cell.  A negative weight goes up on a 1, then down either way.
        span = abs(weight)
        body = "<>"[weight < 0] * span + "0" + "?" * (span % 2) + ">1"
        over, under = _detour(_INPUT, body)
        top += over
        bottom += under
        if weight < 0:
            top.append("<" * span)
            bottom.append(" " * span)
    return top, bottom


def _writes(table: str) -> str:
    """Write ``table``'s complement: entry i ends i + 1 cells below the pointer."""
    return ">".join(table[::-1].translate(_COMPLEMENT)) + ">"


def _drawn(weights: Sequence[int], table: str) -> TemplateLayout:
    """Write ``table`` ahead of a detour an input, and read the cell they reach."""
    top, bottom = _reads(weights)
    writes = _writes(table)
    top.append("<??1?" + writes[0])
    bottom.append(" 0?1?")
    width = sum(map(len, top))
    # The writes fold: row 0 runs its half rightward and ``1?`` turns down into
    # row 1, which runs the rest leftward and wraps into the detours, turned
    # 180 degrees.  The ``1`` lands on a cell the next write covers.
    first = writes[: (len(table) + 1) & ~1]
    folded = writes[len(first) :][::-1].rjust(len(first) + 1) + "?"
    rotated = (part[::-1] if isinstance(part, str) else part for part in top[::-1])
    row0 = first + "1?" + "".join(bottom).ljust(width)[::-1]
    return layout_fragments((row0.rstrip(), "\n", folded, *rotated))


def _whole(truth_table: str, n: int) -> TemplateLayout:
    """Read the whole table, each input weighing as in the row number."""
    return _drawn(*input_weights(truth_table, n))


def _text(part: _Part) -> tuple[str, str]:
    """Join a part's two rows, a slot being a ``$``."""
    top, bottom = part
    return "".join(p if isinstance(p, str) else "$" for p in top), "".join(bottom)


def _marks(answers: str) -> str:
    """Return the marks for the answers to four rows, by a first input and a last.

    A group is three cells, each left at the first input or set to 0 or 1.  The
    last input picks two neighbours, and the answer is whether they agree.  So
    the cells at each side have two answers, a first input each: beside a middle
    cell left at the input, 11 is left too and 10 and 01 are set to 0 and 1.
    00 needs the middle set, and a side left is then 10 beside a 0 and 01
    beside a 1; two sides alike take that one mark as well.
    """
    sides = answers[::2], answers[1::2]
    if "00" in sides or sides in (("10", "10"), ("01", "01")):
        middle = str(int("01" in sides))
        cell = {"11": middle, "00": str(1 - int(middle)), "10": "", "01": ""}
    else:
        middle = ""
        cell = {"11": "", "10": "0", "01": "1"}
    low, high = (cell[side] for side in sides)
    return f"<{high}<{middle}<{low}"


#: The ends of rows 10 to 12, leftward.  A cell of 1 climbs from the last row and
#: tests its neighbour on the first, where a 1 drops to the second; from a cell of
#: 0 the last row goes on to test the neighbour.
_ENDS = (
    " ?10?0?>? ? ?",
    " ?  ? ?  0?1??10?0 ??1?",
    "       >?    ?  ? >??1?",
)


def _paged(table: str, used: Sequence[int], n: int) -> TemplateLayout | None:
    """Branch to one of the grid's row pairs, which marks its own rows' cells.

    The first input sets a page of cells to itself, a 0 on rows 0 to 2 and a 1 on
    rows 3 to 5.  Row 7 writes a strip above them, whose lowest cell alone is 1.
    The next inputs step the pointer into the strip.  A stem goes up a row pair
    for each cell until it reads that 1, the same cell for every pair, and turns
    right: the pair is its page's marks, folded, three cells to four rows.  The
    pages leave by one column, up to the other inputs: the first two of those run
    right on row 8 and the rest left on row 12, up to the group they reach.  None
    below seven inputs.
    """
    best = None
    for front in range(2, len(used) - 4):
        # Rows and stems both grow with the pages: drawing every count, the largest
        # took T ** 2 / 170 cells.
        side = 2 << front
        if best and (side + 13) * (side + 12) > grid_rank(best.source)[0]:
            break
        drawn = _pages(table, used, n, front)
        if drawn:
            best = min(best or drawn, drawn, key=lambda at: grid_rank(at.source))
    return best


def _pages(
    table: str, used: Sequence[int], n: int, front: int
) -> TemplateLayout | None:
    """Draw 2 ** ``front`` pages at the least width that holds them."""
    k = len(used)
    pages = 1 << front
    groups = len(table) // 4 // pages
    # The slots of a row may not wrap, so the wide row starts with a small weight.
    places = [groups >> i for i in range(1, groups.bit_length())]
    places = [places[2], places[0], places[1], *places[3:]]
    steps = [pages >> i for i in range(1, front + 1)] + [3 * at for at in places] + [1]
    weights = [0] * n
    for at, step in zip(used[1:], steps, strict=True):
        weights[at] = step
    cuts = used[0] + 1, used[front + 1], used[front + 3], n
    (head_top, head_low), wide, rest = (
        _text(_reads(weights[a:b][:: 1 - 2 * (a == cuts[1])]))
        for a, b in pairwise(cuts)
    )
    if wide[0].rindex("$") >= len(head_top):
        return None
    # The cells read lie above the pointer here, not below.
    turned = str.maketrans("<>", "><")
    wide_top, wide_low, rest_top, rest_low = (
        row.translate(turned) for row in (*wide, *rest)
    )
    ranked = sorted(range(len(places)), key=lambda i: -places[i])
    order = [*range(1, front + 1), *(front + 1 + i for i in ranked), 0, k - 1]
    rows = read_at(table, order, k)
    marks = []
    # The fewest steps down the strip are the most to its 1.
    for end in range(len(rows), 0, -4 * groups):
        fours = range(end - 4, end - 4 * groups - 4, -4)
        marks.append("".join(_marks(rows[at : at + 4]) for at in fours) + "<")
    least = max(
        (max(map(len, marks)) + 3) // 2 + 5,
        2 * pages + max(len(head_top) + 8, 12),
        len(wide_top) + 4,
        len(rest_top) + 26,
        len(head_top) + rest_top.rindex("$") + 3,
    )
    parts = (head_top, head_low, wide_top, wide_low, rest_top, rest_low)
    drawn = (
        _page_grid(width, 3 * groups, used[0], marks, parts) for width in count(least)
    )
    first, *others = next(filter(None, drawn)).split("$")
    return layout_fragments(
        (first, *(token for text in others for token in (_INPUT, text)))
    )


def _page_grid(
    width: int, cells: int, ignored: int, marks: Sequence[str], parts: Sequence[str]
) -> str | None:
    """Draw the pages ``width`` wide, or None where a row would not hold its part.

    ``ignored`` is the number of inputs before the first one read.
    """
    head_top, head_low, wide_top, wide_low, rest_top, rest_low = parts
    height = 13 + 2 * len(marks)
    stem = width - len(head_top) - 2
    strip = 2 * len(marks)
    grid = [[" "] * width for _ in range(height)]

    def put(row: int, column: int, text: str, step: int = 1) -> None:
        for at, char in enumerate(text):
            if char != " ":
                grid[row][(column + step * at) % width] = char

    # The counter starts on the first input.  Three turns in a square take a row
    # that runs left down; their top is passed on a 0, and a row is left on a cell
    # not yet set.  Both squares over the strip go down its column.
    put(0, width - 1, "$")
    put(0, 0, "???")
    put(1, 1, "?1")
    put(2, 2, "?")
    put(0, width - 3, "1?")
    put(1, width - 2, "?")
    put(4, 0, "??1")
    put(3, 1, "?")
    put(3, width - 2, "1?")
    put(5, width - 1, "?")
    for row in (1, 4):
        put(row, strip - 1, "??0")
        put(row + 1, strip - 1, "?1")
    put(3, strip, "0")
    held = {(0, width - 4), (1, 3), (2, strip + 1), (3, strip - 1), (4, strip + 2)}
    held.add((5, strip + 1))
    zero = [(0, c) for c in range(3, width - 3)]
    zero += [(1, c) for c in range(width - 3, 2, -1)]
    zero += [(2, c) for c in (1, *range(width - 1, strip, -1))]
    one = [(4, c) for c in range(width - 2, 2, -1)]
    one += [(3, c) for c in range(2, width - 2)]
    one += [(5, c) for c in range(width - 2, strip, -1)]
    for path, code in ((zero, "$0" * ignored + "0>" * cells), (one, "1>" * cells)):
        left = code
        for row, column in path:
            if not left:
                break
            if column == stem or grid[row][column] != " ":
                continue
            if left[0] == ">" or (row, column) not in held:
                put(row, column, left[0])
                left = left[1:]
        if left:
            return None
    ones = _writes("1" * (len(marks) - 1) + "0")
    put(7, strip, "?" + ones + head_top + "1?", -1)
    put(6, -1, head_low, -1)
    for page, line in enumerate(marks):
        # The fold's 1 lands on a new cell, whose own value follows.
        folds = [
            at + 1
            for at, char in enumerate(line[: width - 4])
            if char == "<" and line[at + 1 : at + 2] != "<"
        ]
        if not folds or len(line) - folds[-1] > width - 5:
            return None
        low = height - 1 - 2 * page
        put(low - 1, stem, "?0" + line[: folds[-1]])
        put(low - 1, stem - 2, "1?")
        put(low, stem - 1, "?" + line[folds[-1] :], -1)
        put(low, stem + 2, "1?<", -1)
    put(9, stem + 1, "1")
    put(8, stem + 1, "?" + wide_top)
    put(9, stem + 2, wide_low)
    put(8, stem - 1, "1?")
    blank = " " * len(rest_low)
    put(12, stem, "?" + rest_top + _ENDS[2], -1)
    put(11, stem - 1, rest_low + _ENDS[1], -1)
    put(10, stem - 1, blank + _ENDS[0], -1)
    # The first row is full: the counter starts on its last cell.
    return "\n".join("".join(row).rstrip() for row in grid)


def vertical_bar(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vertical_bar_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


# Tree leaves: write 0 to pass the first ``?``, then a loop whose ``?``s read
# 1.  The run first repeats at the cell after the last write: a 0 leaf
# writes 0 there and 1 after, so the pointer's cell is the leaf's bit.
_LEAVES = {"0": ("0?01?", " ?  ?"), "1": ("0?11?", " ?  ?")}


def _shapes(n: int) -> list[tuple[int, int, bool]]:
    """Height, width and stacking of a subtree over ``h`` inputs, by ``h``.

    Its entry is the node ``?`` at (0, 0), heading right; column -1 holds
    counter-clockwise bends below row 0.  Stacked, the 1-child sits under
    the 0-child; otherwise beside it, under a row-0 corridor.  Each depth
    takes the squarer, so the area grows as T.
    """
    shapes = [(2, 5, False)]
    for _ in range(n):
        height, width, _ = shapes[-1]
        stacked = (2 * height, width + 2, True)
        beside = (height + 1, 2 * width + 5, False)
        shapes.append(min(stacked, beside, key=lambda s: rendered_side(s[1], s[0])))
    return shapes


def _tree(truth_table: str) -> TemplateLayout:
    """A decision tree: input i's bit is read once, so its cell is free scratch.

    The inputs go on cells 0..n-1; each node reads one and moves right.  A
    turn after a read needs only that cell set to 1, and a counter-clockwise
    bend is three ``?``s in a 2x2 block.  The 1-branch turns down at the
    node and is already on a 1.
    """
    n = _validate_truth_table(truth_table)
    shapes = _shapes(n)
    prefix = len(">".join("$" * n)) + n - 1
    height, width, _ = shapes[n]
    grid = [[" "] * (prefix + 1 + width) for _ in range(height)]

    def cell(row: int, col: int, char: str) -> None:
        grid[row][col] = char

    def place(h: int, row: int, col: int, index: int) -> None:
        if not h:
            for dr, line in enumerate(_LEAVES[truth_table[index]]):
                for dc, char in enumerate(line):
                    cell(row + dr, col + dc, char)
            return
        child_height, child_width, _ = shapes[h - 1]
        stacked = shapes[h][2]
        zero, one = 2 * index, 2 * index + 1
        cell(row, col, "?")
        if stacked:
            cell(row, col + 1, ">")
            place(h - 1, row, col + 2, zero)
            bend = row + child_height + 1
            for r, c in ((bend, col), (bend, col - 1), (bend - 1, col - 1)):
                cell(r, c, "?")
            cell(bend - 1, col + 1, ">")
            place(h - 1, bend - 1, col + 2, one)
            return
        for r, c in ((row + 2, col), (row + 2, col - 1), (row + 1, col - 1)):
            cell(r, c, "?")
        cell(row + 1, col + 1, ">")
        place(h - 1, row + 1, col + 2, one)
        turn = col + child_width + 3
        cell(row, col + 1, "1")
        for r, c in (
            (row, turn),
            (row + 2, turn),
            (row + 2, turn - 1),
            (row + 1, turn - 1),
        ):
            cell(r, c, "?")
        cell(row + 1, turn + 1, ">")
        place(h - 1, row + 1, turn + 2, zero)

    place(n, 0, prefix + 1, 0)
    lines = ["".join(row).rstrip() for row in grid]
    head: list[TemplateToken] = []
    for i in range(n):
        head += [">"] * bool(i) + [_INPUT]
    head.append("<" * (n - 1) + lines[0][prefix:])
    # The start cell runs first: it must be a no-op.
    if len(lines[0]) == max(map(len, lines)):
        head.append(" ")
    return layout_fragments((*head, "\n", "\n".join(lines[1:])))


def vertical_bar_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout or a decision tree folded square, whichever is squarer."""
    default = request.template_source()
    tree = _tree(request.table)

    def score(layout: TemplateLayout) -> tuple[int, int]:
        rows = layout.source.split("\n")
        return rendered_side(max(map(len, rows)), len(rows)), len(layout.source)

    return min(default, tree, key=score)
