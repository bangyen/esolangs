"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

The read takes two rows.  The table's complement is written one cell an index,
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

The weights are the inputs' places, so the sum is the row (:func:`_rows`; n=12
random 171,720 -> 16,592 cells), or those of a sum of either sign that decides
the table (n=12 majority 16,592 -> 284 cells).

A decision tree folded square (:func:`_tree`) serves any table, and balances the
rows, whose detours are straight runs of up to T/2 cells.

A walk's state is a row of the grid (:mod:`.walk`; n=12 two adjacent ones
16,592 -> 480 cells).

Size:
    O(T) cells: 112 at n=4 parity, 4,272 at n=10 random 1847; n=4 parity: 110 chars.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    SignedSum,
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
    """Return the tree, the read or the walk, whichever covers the least area."""
    n = _validate_truth_table(truth_table)
    drawn = [_tree(truth_table)]
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    for summed in (_rows(table), signed_sum(table, len(used))):
        if summed is not None:
            weights = [0] * n
            for i, weight in zip(used, summed.weights, strict=True):
                weights[i] = weight
            drawn.append(_drawn(weights, summed.outputs))
    if (walk := grid_walk(truth_table, n, _INPUT)) is not None:
        drawn.append(layout_fragments(walk))
    return min(drawn, key=lambda layout: grid_rank(layout.source))


def _rows(table: str) -> SignedSum | None:
    """Return ``table`` as the sum that is its row."""
    size = len(table)
    return SignedSum(tuple(size >> i for i in range(1, size.bit_length())), 0, table)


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
