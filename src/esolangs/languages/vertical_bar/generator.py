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
majority 284 cells).  Any table is read in pages (:func:`_paged`): the first
inputs pick the one page of rows whose 0s are marked on cleared cells, and the
others weigh their places in it (n=12 random 171,720 -> 8,364 cells).

A decision tree folded square (:func:`_tree`) serves small tables, and balances
the rows.

A walk's state is a row of the grid (:mod:`.walk`; n=12 two adjacent ones
480 cells).

Size:
    O(T) cells: 112 at n=4 parity, 3,150 at n=10 random 1847; n=4 parity: 110 chars.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    essential_inputs,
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
    drawn = [_tree(truth_table)]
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


def _text(part: _Part) -> tuple[str, str]:
    """Join a part's two rows, a slot being a ``$``."""
    top, bottom = part
    return "".join(p if isinstance(p, str) else "$" for p in top), "".join(bottom)


def _marks(page: str) -> str:
    """Step down a cleared cell a row, the last row first, and set each 0's to 1."""
    return "".join("<" if row == "1" else "<1" for row in page[::-1])


def _paged(table: str, used: Sequence[int], n: int) -> TemplateLayout | None:
    """Branch to one of the grid's row pairs, which marks its own rows' cells.

    Rows 0 to 2 clear a page of cells and row 4 writes a strip above them, whose
    lowest cell alone is 1.  The first inputs step the pointer into the strip.  A
    stem goes up a row pair for each cell until it reads that 1, the same cell
    for every pair, and turns right: the pair is its page's marks, folded.  The
    pages leave by one column, up to the other inputs: the first of those runs
    right on row 5 and the rest left on row 8, up to the cell they reach.  None
    below three inputs.
    """
    if len(used) < 3:
        return None
    options = []
    for front in range(1, len(used) - 1):
        pages = 1 << front
        size = len(table) // pages
        weights = [0] * n
        for i, at in enumerate(used):
            weights[at] = 1 << ((front if i < front else len(used)) - 1 - i)
        cut = used[front]
        groups = weights[:cut], weights[cut : cut + 1], weights[cut + 1 :]
        parts = [_text(_reads(group)) for group in groups]
        head, wide, rest = (len(top) for top, _ in parts)
        starts = range(0, len(table), size)
        most = max(table.count("0", start, start + size) for start in starts)
        width = max(
            (size + most + 3) // 2 + 5,
            (2 * size + 2 * pages + 20) // 3,
            2 * pages + head + 8,
            wide + 4,
            rest + 14,
            # The slots of row 8 may not wrap: that would change their order.
            head + parts[2][0].rindex("$") + 3,
        )
        options.append((width * (9 + 2 * pages), front, width, parts))
    _, front, width, parts = min(options)
    head_top, head_low = parts[0]
    # The cells read lie above the pointer here, not below.
    turned = str.maketrans("<>", "><")
    (wide_top, wide_low), (rest_top, rest_low) = (
        (top.translate(turned), low.translate(turned)) for top, low in parts[1:]
    )
    pages = 1 << front
    size = len(table) // pages
    height = 9 + 2 * pages
    grid = [[" "] * width for _ in range(height)]

    def put(row: int, column: int, text: str, step: int = 1) -> None:
        for at, char in enumerate(text):
            if char != " ":
                grid[row][(column + step * at) % width] = char

    stem = width - len(head_top) - 2
    strip = 2 * pages
    # Row 0 runs right and the others left, row 2 wrapping.  Three turns in a
    # square take row 1 down at the left edge, and row 2 to the strip.  The
    # square's top is passed on a 0, and a row is left on a cell not yet cleared.
    bends = {(0, 1), (0, 2), (1, strip - 1), (1, strip)}
    last = {
        (0, width - 4): ">",
        (1, strip + 1): "0",
        (1, 3): ">",
        (2, strip + 1): ">",
    }
    runs = (
        range(width - 3),
        range(width - 3, 2, -1),
        (1, 0, *range(width - 1, strip, -1)),
    )
    clear = "0"
    for row, columns in enumerate(runs):
        for column in columns:
            if (row, column) in bends:
                put(row, column, "?")
            elif column != stem and last.get((row, column), clear) == clear:
                put(row, column, clear)
                clear = ">" if clear == "0" else "0"
    put(0, width - 3, "1?")
    put(1, width - 2, "?")
    put(1, 1, "?1")
    put(2, 2, "?")
    put(2, strip - 1, "?1")
    put(4, strip, "?" + _writes("1" * (pages - 1) + "0") + head_top + "1?", -1)
    put(3, -1, head_low, -1)
    for page in range(pages):
        # The fewest steps down the strip are the most to its 1.
        start = len(table) - (page + 1) * size
        marks = _marks(table[start : start + size]) + "<"
        # The fold's 1 lands on a new cell, whose own value follows.
        fold = marks.rindex("<", 0, width - 4) + 1
        back = marks[fold:] if marks[fold : fold + 1] == "1" else "0" + marks[fold:]
        low = height - 1 - 2 * page
        put(low - 1, stem, "?0" + marks[:fold])
        put(low - 1, stem - 2, "1?")
        put(low, stem - 1, "?" + back, -1)
        put(low, stem + 2, "1?<", -1)
    put(6, stem + 1, "1")
    put(5, stem + 1, "?" + wide_top)
    put(6, stem + 2, wide_low)
    put(5, stem - 1, "1?")
    # A 0 turns up into a leaf as the tree's; a 1 is written by the square.
    put(8, stem, "?" + rest_top + " ?  ? >??1?", -1)
    put(7, stem - 1, rest_low + " ?10?0 ??1?", -1)
    first, *others = "\n".join(
        ["".join(grid[0]), *("".join(row).rstrip() for row in grid[1:])]
    ).split("$")
    return layout_fragments(
        (first, *(token for text in others for token in (_INPUT, text)))
    )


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
