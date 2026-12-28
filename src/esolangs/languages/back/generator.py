r"""Back Boolean program generator: a decision tree over a loaded tape.

The first row embeds each input once, a primer and its run, and turns down into
the tree, which grows west.
The last tested input is held in answer cell ``n``; earlier tested cells feed
``+\>`` branches. Equal halves advance without a test. Pair leaves then
preserve, complement, clear or set the held bit. The last cell
of the halt's dump is the answer; earlier cells are input storage or scratch,
not a preserved input copy.
Width requests retain the descending layout or one-column full parity reader.
A chunk route races the tree: a top tree writes each leaf's ``2^m`` table bits,
two a cell, and the inputs left, read only then, slide the pointer to the row's
bit (:func:`_packed_back`).
A table that at most 40 states answer races a walk whose state is a row
of the grid (:mod:`.walk`; two adjacent ones at n=12: 144 cells).

Size:
    O(T) cells; n=8 constant zero: 25 chars; n=8 random 1847: 635 chars,
    n=10 random 1847: 1,873 chars; n=12 random 1847: 6,370 chars.
    Area, rows x longest row: the comb is at most (T/2+1)(4n+1).

Decisions:
    A node whose one-subtree equals the zero-subtree of the next node on its
    level draws none: the beam falls down the column onto that node's mirror
    and turns east into the zero side.  Straight-fall area: see
    [ablations.fall_through_sharing].  A wrap of the level's last node onto its first
    (from eight rows up) was retired: 0.0% by area and by chars on random
    tables and on parity, majority, and/or and a threshold at n=7..12
    ([ablations.wrap_race]).  ``balance=True`` races the layouts by
    squareness.  Counts and weighted sums of the inputs, a folded default, two
    tables looked up in turn, other chunk widths, and other orders and numberings
    of the walk were retired 2026-12-24, and a balanced fold and the walk with its
    ends paired 2026-12-25: beside the routes kept, none saved 10% on two of the 12
    benchmark tables.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import pairwise

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.algebraic import parity_bias
from esolangs.generation.grid import grid_area, grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table, move_text, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
    layout_tokens,
)
from esolangs.generation.wrap import balance_score
from esolangs.languages.back.descriptor import PAIR
from esolangs.languages.back.walk import grid_walks

_Node = tuple[int, int]
_Grid = dict[tuple[int, int], TemplateToken]
_SubtreeIds = tuple[tuple[int, ...], ...]


#: Finisher for a cell primed to 1: ``-`` flips it to 0, ``+`` is inert.
#: Both are one grid cell, so a run is the exact width of its program.
#: Pair leaves act on the input bit already held in the answer cell.
_PAIR_FINISHERS = {"01": "*", "10": "-*", "00": "+-*", "11": "+--*"}
#: What makes a cell a pair of answers, by the input's bit, and steps past it: the
#: cell holds that bit in an even place and its inverse in an odd one.
_PAIRS = (
    {"01": ">", "10": "->", "00": "+->", "11": "+-->"},
    {"10": ">", "01": "->", "00": "+->", "11": "+-->"},
)
_BACK_INPUT = InputSlot(1, PAIR)
_MIRROR: dict[TemplateToken, TemplateToken] = {"/": "\\", "\\": "/"}


def _extent(grid: _Grid) -> tuple[int, int]:
    """Return the rows and columns ``grid`` spans, counted from zero."""
    return (
        max(r for r, _ in grid) + 1,
        max(c for _, c in grid) + 1,
    )


def _render(rows: list[dict[int, TemplateToken]]) -> TemplateLayout:
    """Join sparse rows and record their input cells in reading order."""
    lines: list[str] = []
    spans: list[tuple[int, int]] = []
    offset = 0
    for cells in rows:
        line = [" "] * (max(cells, default=-1) + 1)
        slots = []
        for column, cell in cells.items():
            if isinstance(cell, InputSlot):
                slots.append(column)
                line[column] = TEMPLATE_CHAR
            else:
                line[column] = cell
        spans.extend((offset + column, offset + column + 1) for column in sorted(slots))
        lines.append("".join(line))
        offset += len(line) + 1
    return TemplateLayout("\n".join(lines), tuple(spans), (PAIR,) * len(spans))


def _rows(grid: _Grid) -> list[dict[int, TemplateToken]]:
    """Group the cells of ``grid`` by row."""
    rows: list[dict[int, TemplateToken]] = [{} for _ in range(_extent(grid)[0])]
    for (row, column), cell in grid.items():
        rows[row][column] = cell
    return rows


def _under_load(tree: _Grid, units: list[TemplateToken]) -> _Grid:
    """Mirror an east-growing ``tree`` with its root at (0, 1) under a row of load.

    The beam starts on the load, turns south at its end and enters the root
    heading west: the tree's padding lands at line ends, where it is stripped.
    """
    last = max(len(units), *(column for _, column in tree))
    grid: _Grid = {(0, column): unit for column, unit in enumerate(units)}
    grid[0, last] = "\\"
    grid[1, last] = "/"
    for (row, column), char in tree.items():
        grid[1 + row, last - column] = _MIRROR.get(char, char)
    return grid


def _descending_back(grid: _Grid, units: list[TemplateToken]) -> TemplateLayout:
    """Reflect the tree below a downward loader, without outer entry columns."""
    top = len(units) + 1
    last = max(column for _, column in grid)
    turned: _Grid = {(row, last): unit for row, unit in enumerate(["\\", *units, "/"])}
    for (row, column), char in grid.items():
        turned[top + row, last - column] = _MIRROR.get(char, char)
    return _render(_rows(turned))


def _back_parity(truth_table: str, n: int) -> TemplateLayout | None:
    """Return a one-column parity accumulator, or None for another function."""
    bias = parity_bias(truth_table)
    if bias is None:
        return None
    # The primer flips the accumulator. Zero flips it back; one keeps it,
    # and its possible skip consumes only the blank spacer, not the next bit.
    rows: list[TemplateToken] = ["\\", *(">" * n), *(["-"] if bias else [])]
    for _ in range(n):
        rows.extend(("-", _BACK_INPUT, " "))
    return layout_tokens([*rows, "*"], 1)


def _packed_back(
    table: str,
    weights: Sequence[int],
    m: int,
    *,
    ids: _SubtreeIds | None = None,
) -> TemplateLayout | None:
    """Write a chunk of ``2^m`` answers per top leaf, then slide along it.

    The tape is the tree's inputs, the first of the last ``m`` and 1s in every
    other cell.  A leaf moves the pointer on by that input, so each cell it then
    passes holds the input or its inverse, by turns, and becomes the answers for
    both its bits: ``2^(m-1)`` cells a chunk (:data:`_PAIRS`).

    Every leaf leaves the pointer past them on a 0; there each of the other inputs
    is read, and a 1 moves the pointer on by its place in the chunk.  A chunk's
    length back is the row's bit.  A 0 halts at once, on a tape that ends in the 0
    the pointer slid to; a 1 returns there and sets it.
    """
    n = len(weights)
    essential = [i for i, weight in enumerate(weights) if weight]
    u = len(essential)
    top = u - m
    if top < 1:
        return None
    size = 1 << m - 1
    first = essential[top] + 1
    # An ignored input borrows the next cell loaded, or the chunk's first.
    cells = [essential.index(i) if weights[i] else top for i in range(first)]
    units: list[TemplateToken] = [*"-<<" * (size // 2), *"<" * (top - 1)]
    units += _back_load(list(range(first)), cells, weights, top, 0)

    tree = subtree_ids(table) if ids is None else ids
    grid: _Grid = {}
    next_row = 1
    ends: list[tuple[int, int]] = []

    def put(row: int, col: int, code: Sequence[TemplateToken]) -> None:
        grid.update({(row, col + k): char for k, char in enumerate(code)})

    def emit_top(level: int, lo: int, row: int, col: int) -> None:
        nonlocal next_row
        if level == top or tree[level][lo >> (u - level)] < 2:
            # A leaf or a constant subtree spans at least 2^m entries.
            zeros, ones = table[lo : lo + size], table[lo + size : lo + 2 * size]
            pairs = zip(zeros, ones, strict=True)
            chunk = (_PAIRS[k % 2][a + b] for k, (a, b) in enumerate(pairs))
            code = ">" * (top - level) + "+>" + "".join(chunk)
            put(row, col, code)
            ends.append((row, col + len(code)))
            return
        block = lo >> (u - level)
        if tree[level + 1][2 * block] == tree[level + 1][2 * block + 1]:
            put(row, col, ">")
            emit_top(level + 1, lo, row, col + 3)
            return
        put(row, col, "+\\>")
        emit_top(level + 1, lo, row, col + 3)
        below = next_row
        next_row += 1
        put(below, col + 1, "\\>")
        emit_top(level + 1, lo + (1 << (u - level - 1)), below, col + 3)

    emit_top(0, 0, 0, 1)

    # A 1 drops to the lower row and moves there.  A 0 runs on above it, on a zero
    # cell, so the ``+`` skips the mirror that brings the 1 back up.
    slide: list[TemplateToken] = []
    lower = ""
    for i in range(first, n):
        if not weights[i]:
            slide += [_BACK_INPUT, "-"]
            lower += "  "
            continue
        step = size >> (essential.index(i) - top)
        if step == 1:
            # A one-cell step needs no detour: a 0 clears the cell again and the
            # ``+`` skips the ``>``; a 1 leaves it set and moves on, as below.
            slide += ["-", _BACK_INPUT, "+", ">"]
            lower += "    "
            continue
        slide += ["-", _BACK_INPUT, "+", "\\", *" " * (step - 1), "+", "/"]
        lower += "   \\" + ">" * step + "/"

    bus = max(len(units) - 2, *(col for _, col in ends))
    for row, _ in ends:
        col = bus + 2 * (~row & 1)
        if row:
            grid[row - 1, col] = "+"
        grid[row, col] = "\\"
    grid = _under_load(grid, units)
    # The first leaf's exit is skipped from the load's row.
    grid[0, 0] = grid.get((0, 0), "+")
    # Both exits turn east, the outer one skipping the inner's mirror.
    row = next_row + 1
    put(row, 0, ["\\", "+", "\\", *slide, " ", *"<" * size, "+", "\\", "*"])
    put(row + 1, 3, lower + "*-" + ">" * size + "/")
    return _render(_rows({at: char for at, char in grid.items() if char != " "}))


def back(truth_table: str, width: int | None = None) -> str:
    """Build a Back template; ``truth_table`` has length ``2**n``, MSB first."""
    return _layout(truth_table, width).source


def _layout(
    truth_table: str,
    width: int | None,
    *,
    balance: bool = False,
) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        # [ablations.constant_table_audit_20261101]: each run clears cell 0.
        units = [*(_BACK_INPUT, "-") * n, *(">" * n)]
        units += (["-"] if answer == "1" else []) + ["*"]
        flat = layout_fragments(units)
        if not balance and (width is None or width >= len(flat.source)):
            return flat
        vertical = layout_tokens(["\\", *units], 1)
        if balance:
            return min(
                flat,
                vertical,
                key=lambda layout: balance_score(layout.source),
            )
        return vertical

    weights, table = input_weights(truth_table, n)
    ids = subtree_ids(table)
    levels = len(table).bit_length() - 1
    comb = _back_ordered(table, width, weights, ids=ids)
    if width is not None:
        if 0 < width < grid_width(comb.source):
            return _back_parity(truth_table, n) or comb
        return comb

    candidates = [comb]
    # Within 3% of the best width on a random table at n = 6..14, 10% at n = 5.
    packed = _packed_back(table, weights, (levels + 3) // 2, ids=ids)
    if packed is not None:
        candidates.append(packed)
    if balance:
        candidates.append(_layout(truth_table, 1))
    area = min(grid_area(layout.source) for layout in candidates)
    candidates += map(_render, grid_walks(truth_table, n, _BACK_INPUT, area))
    rank = balance_score if balance else grid_rank
    return min(candidates, key=lambda layout: rank(layout.source))


def _back_pointer_walk(frm: int, to: int) -> list[str]:
    """Move the pointer from cell ``frm`` to cell ``to``, one move per row."""
    return list(move_text(frm, to, ">", "<"))


def _back_load(
    order: list[int],
    cells: list[int],
    weights: Sequence[int],
    levels: int,
    n: int,
) -> list[TemplateToken]:
    """Load the inputs in ``order``, visit the answer cell and come home.

    ``cells[i]`` is the tape cell input ``i`` loads into and ``weights[i]``
    is zero for an ignored input.
    """
    # An ignored input borrows the cell loaded after it, or a spare one.
    borrowed = dict(enumerate(cells))
    spare = levels
    for i in reversed(order):
        if weights[i]:
            spare = cells[i]
        borrowed[i] = spare
    units: list[TemplateToken] = []
    at = 0
    for i in order:
        # Primer '-' then the run, one row each (the beam reads one cell
        # per row).  Bit on the trailing row so every load row executes;
        # the walk goes before the pair, never between, or the height
        # leaks the bit.
        units.extend(_back_pointer_walk(at, borrowed[i]))
        units.extend(("-", _BACK_INPUT) if weights[i] else (_BACK_INPUT, "-"))
        at = borrowed[i]
    if n not in borrowed.values():
        # The dump ends at the last cell visited, which has to be the answer.
        units.extend(_back_pointer_walk(at, n))
        at = n
    units.extend("<" * at)
    return units


@dataclass
class _BackContext:
    """One build's tested levels (one less than the table), plan and draw state.

    A single context is threaded through both phases instead of passing the
    table, its geometry, and the plan from helper to helper: ``plan`` fills
    ``shared``, then ``draw`` fills ``grid``/``where`` reading that plan.
    """

    truth_table: str
    levels: int
    n: int
    vertical: bool = False
    shared: set[_Node] = field(default_factory=set)
    ids: Sequence[Sequence[int]] = field(default_factory=list)
    grid: _Grid = field(default_factory=dict)
    where: dict[_Node, tuple[int, int]] = field(default_factory=dict)
    next_row: int = 1

    def leaf(self, level: int, value: str, row: int, col: int) -> None:
        """Emit a leaf finisher at ``(row, col)``."""
        # Walk to the held input; the pair finisher computes its unary function.
        code = ">" * (self.n - level) + _PAIR_FINISHERS[value]
        if self.vertical:
            # Reserved DFS rows turn leaf finishers down without widening the tree.
            self.grid[(row, col)] = "\\"
            for k, ch in enumerate(code, 1):
                self.grid[(row + k, col)] = ch
            self.next_row = max(self.next_row, row + len(code) + 1)
        else:
            for k, ch in enumerate(code):
                self.grid[(row, col + k)] = ch

    def emit(self, level: int, lo: int, hi: int, row: int, col: int) -> None:
        """Emit rows ``[lo, hi)``; pass wires retain the fall columns' alignment."""
        if level == self.levels or self.ids[level][lo // (hi - lo)] < 2:
            self.leaf(level, self.truth_table[lo : lo + 2], row, col)
            return
        mid = lo + (hi - lo) // 2
        block = lo // (hi - lo)
        # Canonical equal halves do not test or draw a one-edge.
        if self.ids[level + 1][2 * block] == self.ids[level + 1][2 * block + 1]:
            self.grid[row, col] = ">"
            self.emit(level + 1, lo, mid, row, col + 3)
            return
        self.grid[(row, col)] = "+"
        self.grid[(row, col + 1)] = "\\"
        self.grid[(row, col + 2)] = ">"
        self.where[level, block] = (row, col + 1)
        self.emit(level + 1, lo, mid, row, col + 3)  # zero (bit=0) straight
        if (level, block) in self.shared:
            return
        nrow = self.next_row
        self.next_row += 1
        self.grid[(nrow, col + 1)] = "\\"
        self.grid[(nrow, col + 2)] = ">"
        self.emit(level + 1, mid, hi, nrow, col + 3)  # one (bit=1) child

    def draw(self) -> tuple[_Grid, dict[_Node, tuple[int, int]]]:
        """Draw the tree; return its cells and each node's cell by (level, block).

        A node in ``shared`` draws no one-subtree: its mirror drops the beam
        down the column to the next mirror below, the zero-side entry of the
        next node on that level.
        """
        self.grid, self.where, self.next_row = {}, {}, 1
        # Tree root at column 1, the beam arriving rightward.
        self.emit(0, 0, len(self.truth_table), 0, 1)
        return self.grid, self.where

    def level_events(
        self, events: list[int | None], level: int, block: int, k: int
    ) -> None:
        """Append what column ``3k + 2`` meets, in text order, to ``events``.

        A level-``k`` node is its block number; ``None`` is a horizontal leaf
        shallower than ``k`` whose finisher runs through the column (it ends
        at column ``2 * level + n + len(finisher)``).  One-subtrees of ``shared``
        nodes are cut, and nothing deeper than ``k`` reaches the column.
        Rows are numbered in this order, so a beam falling down the column
        meets the events in it.
        """
        size = 2 ** (self.levels + 1 - level)
        low = block * size
        if level == self.levels or self.ids[level][block] < 2:
            if not self.vertical and (
                2 * level
                + self.n
                + len(_PAIR_FINISHERS[self.truth_table[low : low + 2]])
                >= 3 * k + 2
            ):
                events.append(None)
            return
        if self.ids[level + 1][2 * block] == self.ids[level + 1][2 * block + 1]:
            if level < k:
                self.level_events(events, level + 1, 2 * block, k)
            return
        if level == k:
            events.append(block)
            return
        self.level_events(events, level + 1, 2 * block, k)
        if (level, block) not in self.shared:
            self.level_events(events, level + 1, 2 * block + 1, k)

    def plan(self) -> set[_Node]:
        """Pick the nodes whose one-edge can fall onto an equal zero-side subtree.

        Level by level: a node qualifies when the next node on its level (in
        text order) has an equal zero subtree and its beam, falling down
        column ``3k + 2``, meets that node's mirror before anything else.
        That is decided from the walk's order alone (``level_events``), not
        by drawing.
        """
        for k in range(self.levels):
            events: list[int | None] = []
            self.level_events(events, 0, 0, k)
            order = [event for event in events if event is not None]
            follower = dict(pairwise(order))
            landing = dict(pairwise(events))
            self.shared.update(
                (k, a)
                for a, b in follower.items()
                if self.ids[k + 1][2 * a + 1] == self.ids[k + 1][2 * b]
                and landing[a] == b
            )
        return self.shared


def _back_ordered(
    truth_table: str,
    width: int | None = None,
    weights: Sequence[int] | None = None,
    *,
    ids: _SubtreeIds | None = None,
) -> TemplateLayout:
    r"""Build one Back template, loading its inputs in order.

    A node tests the current cell, *then* advances, so level ``k`` tests cell
    ``k`` and input ``k`` must load there, except the held final bit, which
    loads into cell ``n``.  With all inputs essential the reflected loader walks
    ``2n`` moves, each before its input pair.
    A ``-``/run pair is never split, so both bits still cost two rows.

    ``weights`` names the stream inputs, zero for an ignored one: the table
    indexes the rest, and the answer cell stays at the stream's input count.
    An ignored input's run lands on the empty cell the next load fills and
    a ``-`` follows it: a zero's ``-`` sets the cell and the ``-`` clears it,
    a one's ``+`` meets the empty cell and skips the ``-``. Two fixed rows,
    with the borrowed cell empty again.
    """
    levels = _validate_truth_table(truth_table)
    if weights is None:
        weights = [1] * levels
    n = len(weights)

    cells = [levels] * n
    for level, i in enumerate(i for i, weight in enumerate(weights) if weight):
        # [ablations.answer_cell_preload_20261102]: the final bit is a leaf input.
        cells[i] = n if level == levels - 1 else level

    tree = subtree_ids(truth_table) if ids is None else ids

    def build(*, vertical: bool) -> _Grid:
        """Plan then draw one layout, both phases sharing one context."""
        context = _BackContext(
            truth_table=truth_table,
            levels=levels - 1,
            n=n,
            vertical=vertical,
            ids=tree,
        )
        context.plan()
        return context.draw()[0]

    grid = build(vertical=False)
    units = _back_load(list(range(n)), cells, weights, levels - 1, n)
    if (
        width is not None
        and width > 0
        and max(len(units), *(c for _, c in grid)) >= width
    ):
        # The vertical layout was strictly narrower than the horizontal one on
        # all 6,892 width builds (tables n<=8, widths 1-1000); only it is built.
        return _descending_back(build(vertical=True), units)

    return _render(_rows(_under_load(grid, units)))


def back_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table, request.width, balance=request.balance)
