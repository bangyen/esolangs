"""Vertical bar Boolean generator: a table on the tape, read at a weighted offset.

Two rows.  The table's complement is written one cell an index, the index 0
cell last, parking the pointer just above it: row 0 writes the first half
and turns down, and row 1 writes the rest leftward and wraps round into the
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

Balanced, a decision tree folded square (:func:`_tree`) replaces it once
squarer: the detours are straight runs of up to T/2 cells.

Interchangeable inputs share a weight, so a symmetric table writes its
answers by count.

Size:
    O(T) characters: 4*2^k+12k+4n+14 for k >= 1 inputs of nonzero weight,
    2 less for each ignored input after the last read one (2n+18 for
    none); at most 4T+16n+14.  n=4 parity: 106 chars.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    signed_sums,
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

_INPUT = InputSlot(1, PAIR)
_COMPLEMENT = str.maketrans("01", "10")


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    lookup = input_weights(truth_table, n)
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 16,590 -> 282 chars.
    plain = SignedSum(lookup.weights, 0, lookup.table)
    return min(
        map(_drawn, [plain, *signed_sums(lookup)]),
        key=lambda layout: len(layout.source),
    )


def _drawn(lookup: SignedSum) -> TemplateLayout:
    """Draw the table's writes and a detour an input."""
    weights, _, table = lookup
    # Index i's complement sits i + 1 cells below where the inputs start.
    writes = ">".join(table[::-1].translate(_COMPLEMENT)) + ">"
    top: list[TemplateToken] = []
    bottom = []
    # The last input's detour first: rotated, the slots read left to right.
    for weight in reversed(weights):
        top.append(_INPUT)
        if not weight:
            # An ignored input's write is overwritten; the 0 keeps slots apart.
            top.append("0")
            bottom.append("  ")
            continue
        # Row 1 runs leftward: down ``weight``, clear the landing cell, and set
        # the one above for the two turns back.  An odd row gets a ``?`` that
        # reads the cleared cell; row 0 matches its length with ``><``.
        # A negative weight goes up on a 1, then down either way: a 0 descends.
        span = abs(weight)
        down = "<>"[weight < 0] * span + "0" + "?" * (span % 2) + ">1"
        top.append(">0?<" + "><" * ((len(down) - 1) // 2) + "?")
        bottom.append("   ?" + down[::-1] + "?")
        if weight < 0:
            top.append("<" * span)
            bottom.append(" " * span)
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
