"""B-tapemark Boolean program generator: a table walked by weighted stages.

The default dialect leaves the table in the program, folded over its first
one or two inputs, and moves the program grid's marker over it from a program the stages
write on the second grid (:mod:`.in_place`).  Constant roots read all inputs
into disposable marks and print a literal answer without that walk.  A
symmetric table also races a counted layout: unit-weight stages address one of
n + 1 copied answers.  Inputs the table cannot tell apart otherwise share a
stage weight, the answers by a count a class ([ablations.class_weights]).
A table few states answer also races a loop with a block of cells a state
(:mod:`.walk`): n=12 two adjacent ones 430 cells against 3,744.

The ``swap_marker="old"`` dialect copies the table onto the blank grid, one
cell per row, rebuilds each stage around its own round-trip landing (see
:meth:`.Builder._stage_old`) and races one wide strip against closed-form
folded strips.

Size:
    Figures are measured on the default dialect (swap_marker='new').
    O(T) source and construction in every layout, O(sqrt(T)) commands in the
    default one; the narrow XOR2 needs nine columns. n=8 and: 279 chars.
    Constants: 2n + 2 cells in one row.
    n=10 random 1847: 2,203 chars, a 28 x 83 grid (2,324 cells).
    n=10 parity: 322 chars (350 cells); the counted layout takes 1,140 cells
    and still wins where the inputs fall in two classes.
    n=14 random 1847: 9,560 chars (10,106 cells);
    n=16 random 1847: 25,806 chars (25,850 cells).
    ``balance`` picks the layout by the rendered side instead of area:
    n=10 random is 86 on a side.
"""

from __future__ import annotations

from collections.abc import Sequence
from math import isqrt

from esolangs.generation.grid import grid_area, grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.b_tapemark.builder import (
    NARROW_STAGE,
    RUN_COLUMN,
    STAGE,
    STAGE_ROWS,
    Builder,
)
from esolangs.languages.b_tapemark.dialect import (
    validate_swap_marker,
)
from esolangs.languages.b_tapemark.in_place import in_place
from esolangs.languages.b_tapemark.walk import walk
from esolangs.runtime._program import Program


def _b_tapemark_narrow(
    table: str, depth: int, weights: Sequence[int], swap_marker: str = "new"
) -> str:
    """Narrow layout: copy on a staircase, compares vertical, indices horizontal.

    ``table`` is painted at the essential inputs; ``weights`` has one stage
    per input, an ignored one crossing no ``|``.
    """
    builder = Builder()
    # The copy beam always travels west; only the connector reverses it.
    for index, bit in enumerate(table):
        row = 2 * index
        builder.row(2, row, f"|{bit}*")
        builder.put(1, row, "/")
        builder.put(5, row, "<" if index == 0 else "/")
        if index + 1 < len(table):
            builder.put(1, row + 1, "\\")
            builder.put(5, row + 1, "\\")
    bottom = 2 * len(table) - 1
    builder.put(1, bottom, "\\")
    builder.put(6, bottom, "/")
    for offset in range(1, 2 * depth + 1):
        builder.put(6, bottom - offset, "|")
    # The climb is outside copy columns 1..5; descent uses empty column 0.
    builder.put(6, -1, "\\")
    builder.put(0, -1, "/")
    first = bottom + 1
    for level in range(depth):
        row = first + STAGE_ROWS * level
        weight = weights[level]
        # Column 8 clears the other arm's turn in column 7, even at weight 1.
        builder.stage(
            0, row, weight, NARROW_STAGE, max(6, 8 - weight), swap_marker=swap_marker
        )
    # Correct the stages' shared horizontal displacement inside their columns.
    tail = first + STAGE_ROWS * depth
    builder.put(0, tail, "\\")
    builder.put(depth + 1, tail, "\\")
    builder.put(depth + 1, tail + 1, "/")
    builder.row(0, tail + 1, "!+" + "|" * (depth - 1))
    return builder.render()


def b_tapemark(
    truth_table: str, width: int | None = None, *, swap_marker: str = "new"
) -> str:
    """Build a B-tapemark program computing ``truth_table``.

    With a ``width``, the table is copied onto the blank grid one cell per
    row, the inputs walk the mark pointer to the row they name, and ``+``
    prints the mark it ends on. When that wide layout exceeds ``width``, a
    staircase copies one entry per row and compact stages retain vertical
    comparisons. Every layout has O(T) source and construction; narrow XOR2
    needs nine columns.

    ``swap_marker`` selects the dialect the stages are built for (see the
    interpreter's ``Dialects`` note); the constant layout swaps nothing
    and serves both.
    """
    return _program(truth_table, width, swap_marker=swap_marker)


def _program(
    truth_table: str,
    width: int | None = None,
    *,
    swap_marker: str,
    balance: bool = False,
) -> str:
    validate_swap_marker(swap_marker)
    depth = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        horizontal = ">" + "-|" * (depth - 1) + "-" + answer + "!"
        if width is None or len(horizontal) <= width:
            return horizontal
        # Each vertical | moves to a fresh mark; the final mirror turns right
        # so the literal digit prints rather than comparing the data mark.
        return "v\n" + "-\n|\n" * (depth - 1) + "-\n\\" + answer + "!"
    if width is not None:
        return _b_tapemark_program(truth_table, width, swap_marker=swap_marker)
    if swap_marker == "old":
        candidates = [
            _b_tapemark_program(truth_table, swap_marker=swap_marker),
            *_closed_forms(truth_table),
        ]
    else:
        # One input's two nonconstant tables are symmetric.
        candidates = (
            [in_place(_grid_lookup(truth_table, depth), balance=balance)]
            if depth > 1
            else []
        )
    used = essential_inputs(truth_table, depth)
    outputs = counted_outputs(read_at(truth_table, used, depth), len(used))
    if outputs is not None:
        # Unit-weight stages address the answer by count of ones, so a
        # symmetric table copies depth + 1 answers instead of 2**depth.  An
        # ignored input's stage weighs nothing; the climb needs depth + 1
        # cells, padded before the answers as the projected walk does.
        weights = tuple(int(i in used) for i in range(depth))
        painted = "0" * (depth + 1 - len(outputs)) + outputs
        candidates.append(_b_tapemark_narrow(painted, depth, weights, swap_marker))
    else:
        # Interchangeable inputs share a stage weight; the answers are by
        # weighted sum, padded for the climb alike.
        for weights, _, answers in signed_sums(input_weights(truth_table, depth)):
            painted = "0" * (depth + 1 - len(answers)) + answers
            candidates.append(_b_tapemark_narrow(painted, depth, weights, swap_marker))
    if swap_marker == "new" and (found := machine(truth_table)) is not None:
        best = min(grid_area(candidate) for candidate in candidates)
        candidates += walk(found, depth, best, balance=balance)
    # See [ablations.area_default].
    default = min(candidates, key=grid_rank)
    return min(default, *candidates, key=balance_score) if balance else default


def _b_tapemark_program(
    truth_table: str,
    width: int | None = None,
    *,
    keep_full_narrow: bool = False,
    swap_marker: str = "new",
) -> str:
    """Build the copied-table walk, retaining the former constant layout."""
    weights, painted = input_weights(truth_table, _validate_truth_table(truth_table))
    depth = len(weights)
    # The table is copied at its essential inputs, and an ignored input's
    # stage crosses no ``|``: it still reads and still steps the pointer once,
    # so the climb and tail stay a stage per input.  A constant keeps all.
    full = tuple(1 << (depth - 1 - i) for i in range(depth))
    if not any(weights):
        painted, weights = truth_table, full
    builder = _wide_cells(painted, weights, swap_marker)
    program = builder.render(reflect=width is not None)
    if width is None or grid_width(program) <= width:
        return program
    # Narrow width is max(9, T/2+7) columns, under the wide 3T+depth+4.
    # The climb of 2*depth rows must end below the connector at row -1, which
    # a painted table of depth entries or fewer cannot house.
    if len(painted) <= depth:
        if keep_full_narrow:
            painted, weights = truth_table, full
        else:
            # The zero-side weights count back from the final copied cell.
            # Unaddressed cells before the projected table house the climb
            # without restoring ignored selectors or their exponentially
            # larger table; padding after it shifts every addressed answer.
            painted = "0" * (depth + 1 - len(painted)) + painted
    return _b_tapemark_narrow(painted, depth, weights, swap_marker)


def _wide_cells(painted: str, weights: Sequence[int], swap_marker: str) -> Builder:
    """Place the wide layout: ``painted`` copied in one row, a stage per weight."""
    size, depth = len(painted), len(weights)
    builder = Builder()

    # Rightmost row first: the beam runs leftwards and the pointer trails
    # it, ``*`` copying the digit it skips and ``|`` stepping the pointer.
    for index, bit in enumerate(painted):
        builder.row(1 + 3 * (size - 1 - index), 0, f"|{bit}*")
    builder.put(3 * size + 1, 0, "<")

    # The copy leaves the pointer on the table's row, where nothing is
    # blank, and a stage needs blank cells to read and copy into: so the
    # pointer climbs clear and the stages walk it back down a row apiece,
    # landing on the table again exactly as they run out.
    builder.climb(0, depth)

    for stage, weight in enumerate(weights):
        builder.stage(-1, 1 + STAGE_ROWS * stage, weight, swap_marker=swap_marker)

    # A stage adds one to the pointer whichever way it branches, so the
    # walk overshoots the addressed row by one per stage but the first.
    tail = 1 + STAGE_ROWS * depth
    builder.finish(tail, depth)
    return builder


def _folded_stage_old(builder: Builder, top: int, weight: int, run: int) -> int:
    """Place one folded stage; return the next top.

    The run owed is ``weight - 2`` (see :meth:`Builder._stage_old`),
    snaking east from the shipped run's first column on the landing row
    and the blank rows inserted after row 3, so a segment holds ``run``
    cells to the shipped east extent; the funnel row is stage row 4's,
    past the inserted band.
    """
    total = max(0, weight - 2)
    segments = [run] * (total // run) + ([total % run] if total % run else [])
    inserted = max(0, 2 * len(segments) - 3) if segments else 0
    for offset, line in enumerate(STAGE):
        builder.row(-1, top + offset + (inserted if offset >= 4 else 0), line)
    start, link = -1 + RUN_COLUMN + 1, -1 + RUN_COLUMN
    if not segments:
        builder.put(link, top + 2, "\\")
        builder.put(link, top + 4, "/")
    for fold, length in enumerate(segments):
        row = top + 2 + 2 * fold
        for col in range(start, start + length):
            builder.put(col, row, "|")
        builder.put(start + length, row, "\\")
        if fold + 1 < len(segments):
            builder.put(start + length, row + 1, "/")
            builder.put(link, row + 1, "/")
            builder.put(link, row + 2, "\\")
        else:
            builder.put(start + length, top + 4 + inserted, "/")
    if weight == 1:
        builder.put(start - 3, top + 4 + inserted, "|")
    elif weight == 0:
        builder.put(start - 3, top + 4 + inserted, "|")
        builder.put(start - 4, top + 4 + inserted, "|")
    return top + STAGE_ROWS + inserted


def _b_tapemark_folded(truth_table: str, copy: int, run: int) -> str:
    """Build the ``old`` dialect's walk with its long rows snaked into strips.

    The copy and the weight runs each act in one direction only (``|``
    moves the pointer with the beam), so ``copy`` entries go per westward
    row and at most ``run`` ``|`` per eastward row, each pair joined by a
    blank row back: the data table stays one row and the stages' arithmetic
    is unchanged.  A stage's runs take its row 2, then blank rows inserted
    after row 3, which every beam crosses straight down.
    """
    weights, painted = input_weights(truth_table, _validate_truth_table(truth_table))
    depth = len(weights)
    builder = Builder()

    # Strip k holds entries k*copy.. on row 2k, read westward from x_east;
    # an eastward blank row 2k+1 joins it to the next via column 1.
    east = 2 + 3 * copy
    strips = -(-len(painted) // copy)
    for index, bit in enumerate(painted):
        strip, slot = divmod(index, copy)
        builder.row(east - 3 - 3 * slot, 2 * strip, f"|{bit}*")
    builder.put(east, 0, "<")
    for strip in range(strips - 1):
        row = 2 * strip
        builder.put(1, row, "/")
        builder.put(1, row + 1, "\\")
        builder.put(east, row + 1, "\\")
        builder.put(east, row + 2, "/")
    last = 2 * (strips - 1)
    builder.climb(last, depth)

    top = last + 1
    for weight in weights:
        top = _folded_stage_old(builder, top, weight, run)
    builder.finish(top, depth)
    return builder.render()


def _closed_forms(table: str) -> list[str]:
    """Return the ``old`` dialect's folded strips (not constant)."""
    depth = _validate_truth_table(table)
    size = len(input_weights(table, depth).table)
    # A run row as wide as a copy row (3 per entry, less the stage's 12
    # columns west of it) won at n=7..10 in a full grid; below that the
    # stages' 7 rows apiece floor the height and runs go unfolded.
    # Folded, the width is 3 * copy + 13 and the height 2T / copy + 9n + 2
    # rows (measured n=6..10); the side is least where the width meets twice
    # the height, 3c^2 + (9 - 18n)c - 4T = 0.
    return [
        _b_tapemark_folded(table, copy, max(1, 3 * copy - 12))
        for copy in _copies(size, depth)
    ]


def _copies(size: int, depth: int) -> set[int]:
    """The closed-form copy lengths for ``size`` entries over ``depth`` stages."""
    half = 18 * depth - 9
    best = (half + isqrt(half * half + 48 * size)) // 6
    # The area model balances its terms proportional to n*c and T/c.
    # Its practical win is an explicit exception to the sustained-share bar
    # ([ablations.area_strip_width_prototype]); the side-fit forms still balance.
    area_copy = max(5, isqrt(104 * size // (63 * depth)))
    return {max(1, copy) for copy in (best, best * 17 // 20, area_copy)}


def _grid_lookup(table: str, depth: int) -> WeightedLookup:
    """Weigh the essential inputs, and one ignored input beside a lone one.

    The in-place table needs two inputs.
    """
    kept = essential_inputs(table, depth)
    if len(kept) == 1:
        kept = sorted((kept[0], int(kept[0] == 0)))
    return input_weights(table, depth, essential=kept)


def b_tapemark_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    marker = request.options.text("swap_marker")
    if request.balance:
        return _program(request.table, swap_marker=marker, balance=True)
    return b_tapemark(request.table, request.width, swap_marker=marker)
