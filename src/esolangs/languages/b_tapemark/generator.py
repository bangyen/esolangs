"""B-tapemark Boolean program generator: a copied table walked by weighted stages.

The table is copied onto the blank grid, one cell per row; each input's stage
walks the mark pointer by its weight when the bit is 0, and ``+`` prints the
mark it ends on.  Constant roots read all inputs into disposable marks and
print a literal answer without that walk. A symmetric table also races a
counted layout: unit-weight stages address one of n + 1 copied answers.

The ``swap_marker="old"`` dialect rebuilds each stage around its own
round-trip landing (see :meth:`_Builder._stage_old`); the copy phase, the
climb and the tail are shared, and on the measured corpus its programs are
no larger than the default dialect's.  When the leading essential input's half
is constant, the default dialect races its stage at weight 0 with the
constant side exiting west to read the rest and print a literal, copying only
the other half (:func:`_lead_exit`).  A constant quarter under the two leading
inputs sends its half into a second program that folds it
(:func:`_quarter_forms`); it wins by area from n=14.

Size:
    Figures are measured on the default dialect (swap_marker='new').
    O(T) source and construction in every layout; the narrow XOR2 needs
    nine columns. n=8 and: 604 chars. Constants: 2n + 2 cells in one row.
    For general tables the default is the least
    by area of the wide strip, the closed-form strips and the 2D data-grid
    layout (:func:`_b_tapemark_2d`, from 4 essential inputs): n=10 random 1847:
    6,752 chars, a 32 x 238 grid (7,616 cells). The counted layout wins
    every symmetric table: n=10 parity: 748 chars.
    n=14 random 1847: 68,846 chars (86,528 cells);
    n=16 random 1847: 252,149 chars (321,800 cells).
    ``balance`` snakes the copy and the weight runs into strips
    (:func:`_b_tapemark_folded`): n=6 random 202 -> 118 on a side, n=10
    3086 -> 243; the stages' seven rows apiece floor the height.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import isqrt

from esolangs.generation.grid import grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import WeightedLookup, input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.languages.b_tapemark.dialect import (
    validate_swap_marker,
)
from esolangs.runtime._program import Program

#: The stage, row by row, with its run of ``|`` left out.  The two ``*``
#: copy a ``\`` and a ``%`` onto the blank grid beside the pointer, ``-``
#: reads the input digit into the pointer's own cell, and ``0`` compares:
#: a match swaps onto the copied pair, which turns the beam and swaps
#: straight back, so the answers leave the compare travelling in different
#: directions.  They rejoin at the last row's ``*``, which skips the arm
#: the other one turns on.
_STAGE = (
    "|/    \\",
    "*\\-|\\ 0",
    "\\   | |",
    "\\|*%/ \\|\\",
    "    /",
    "/   /*  /",
    "|",
)

#: Rows one branch stage occupies, and so the stride between stages.
_STAGE_ROWS = len(_STAGE)

#: The narrow layout's stage: the same rows, packed into fewer columns.
_NARROW_STAGE = (
    "|/   \\",
    "*\\-|\\0",
    "\\   ||",
    "\\|*%/\\|\\",
    "    /",
    "/   /* /",
    "|",
)

#: Column the run of ``|`` starts at, clear of the cells the untaken side
#: uses to rejoin.
_RUN_COLUMN = 9


@dataclass
class _Builder:
    """Place cells on the program grid and render the result."""

    cells: dict[tuple[int, int], str] = field(default_factory=dict)

    def put(self, x: int, y: int, char: str) -> None:
        """Place ``char``, rejecting a conflicting placement."""
        previous = self.cells.setdefault((x, y), char)
        if previous != char:
            raise AssertionError(f"layout collision at {(x, y)}")

    def drop(self, x: int, y: int) -> None:
        """Remove the cell at ``(x, y)``, which must be placed."""
        del self.cells[(x, y)]

    def row(self, x: int, y: int, text: str) -> None:
        """Place ``text`` rightwards from ``(x, y)``, skipping its blanks."""
        for offset, char in enumerate(text):
            if char != " ":
                self.put(x + offset, y, char)

    def stage(
        self,
        x: int,
        y: int,
        weight: int,
        lines: tuple[str, ...] = _STAGE,
        run_start: int | None = None,
        *,
        swap_marker: str = "new",
    ) -> None:
        """Place one input's branch, whose ``0`` side adds ``weight``.

        ``run_start`` is the run's first column (default ``x + _RUN_COLUMN``).

        The beam arrives and leaves downwards, and only the ``0`` side
        crosses the run of ``|``, which is what moves the pointer.
        """
        if swap_marker == "old":
            self._stage_old(x, y, weight, lines)
            return
        for offset, line in enumerate(lines):
            self.row(x, y + offset, line)
        start = x + _RUN_COLUMN if run_start is None else run_start
        for offset in range(weight):
            self.put(start + offset, y + 1, "|")
        turn = start + weight
        self.put(turn, y + 1, "\\")
        self.put(turn, y + 4, "/")

    def _stage_old(self, x: int, y: int, weight: int, lines: tuple[str, ...]) -> None:
        """Place one input's branch for the ``old`` swap-marker dialect.

        Under ``old`` the match side's round trip leaves the beam on the
        compare column's next row, heading east across the very ``|``
        the other side steps south through, and the pointer two columns
        further east than the other side's own dance leaves it: the
        walk still owed is ``weight - 2``, taken as a run of ``|`` on
        that row (or, for weight under 2, as west-stepping ``|`` on
        the funnel row, clear of the other side's south crossing).
        The beam turns south past the stage's last row-3 cell and
        rejoins the shared funnel at row 4's ``/``.
        """
        for offset, line in enumerate(lines):
            self.row(x, y + offset, line)
        landing = 5 if lines is _NARROW_STAGE else 6
        run = max(0, weight - 2)
        for offset in range(run):
            self.put(x + landing + 1 + offset, y + 2, "|")
        turn = x + max(landing + 3, landing + 1 + run)
        self.put(turn, y + 2, "\\")
        self.put(turn, y + 4, "/")
        if weight == 1:
            self.put(x + landing + 1, y + 4, "|")
        elif weight == 0:
            self.put(x + landing + 1, y + 4, "|")
            self.put(x + landing, y + 4, "|")

    def climb(self, y: int, depth: int) -> None:
        """Turn up at ``(0, y)`` into the ``2 * depth`` climb above the copy."""
        self.put(0, y, "\\")
        for step in range(1, 2 * depth + 1):
            self.put(0, -step, "|")
        self.put(0, -2 * depth - 1, "\\")
        self.put(-1, -2 * depth - 1, "/")

    def finish(self, y: int, depth: int) -> None:
        """Close on row ``y``: the ``/``, the printing ``+`` run and ``!``."""
        self.put(-1, y, "/")
        self.row(-depth - 1, y, "+" + "|" * (depth - 1))
        self.put(-depth - 2, y, "!")

    def render(self, *, reflect: bool = False) -> str:
        """Render the bounding box of the placed cells.

        ``reflect`` mirrors the grid top to bottom, mirrors included.  Dropping
        wholly blank rows and columns was retired: it never fired.
        """

        def axis(values: set[int], *, reverse: bool = False) -> list[int]:
            if not values:
                return []
            lo, hi = min(values), max(values)
            return list(range(hi, lo - 1, -1) if reverse else range(lo, hi + 1))

        xs = axis({x for x, _ in self.cells})
        ys = axis({y for _, y in self.cells}, reverse=reflect)
        column = {x: i for i, x in enumerate(xs)}
        # Reflecting leaves every row's length alone.  A horizontal mirror is
        # as faithful but not offered: it moves every ragged edge to the left,
        # where it is rendered.
        symbols = {"/": "\\", "\\": "/"} if reflect else {}
        rows: dict[int, dict[int, str]] = {y: {} for y in ys}
        for (x, y), char in self.cells.items():
            rows[y][column[x]] = symbols.get(char, char)
        # Each row is drawn only as far as its last cell, so cost is the
        # output's size, not its bounding box.
        lines = []
        for y in ys:
            cells = rows[y]
            line = [" "] * (max(cells, default=-1) + 1)
            for i, char in cells.items():
                line[i] = char
            lines.append("".join(line))
        return "\n".join(lines)


#: ``(stage, side, exit)``: that input's stage, built at weight 0, sends the
#: beam reading ``side`` out to print ``exit`` (a digit) or to run it (the
#: cells of a program for that half, :func:`_constant_quarters`).
type _Lead = tuple[int, int, str | _Builder]


def _lead_exit(
    builder: _Builder,
    top: int,
    turn: int,
    tail: int,
    lead: _Lead,
    reads: int,
    depth: int,
) -> None:
    """Route the weight-0 stage at ``top`` out on side ``lead[1]`` to print.

    The exit takes the stage's row 4 west to column -2, which no stage uses,
    and falls past the finish row, whose ``|`` there steps the pointer off
    the stage's ``%`` onto blank cells; the last row reads the remaining
    inputs and prints the digit as a literal, travelling east.  The 0 side
    leaves through the row-4 turn; the 1 side turns west at column 7
    instead of falling to row 5, so the 0 side falls a row further to
    reach row 5 past it.
    """
    _, side, digit = lead
    builder.drop(3, top + 4)
    if side:
        builder.drop(3, top + 5)
        builder.drop(7, top + 5)
        builder.drop(turn, top + 4)
        builder.put(turn, top + 5, "/")
        builder.put(7, top + 4, "/")
    builder.put(-2, top + 4, "/")
    if isinstance(digit, str):
        builder.put(-2, tail + 1, "\\")
        builder.row(-1, tail + 1, "-|" * reads + digit + "!")
        return
    _embed(builder, digit, top, tail, depth)


def _embed(builder: _Builder, sub: _Builder, top: int, tail: int, depth: int) -> None:
    """Fall from the exit at ``(-2, top + 4)`` into ``sub``, placed below.

    ``sub`` runs as it would alone, entering its ``<`` heading west, so its
    data must land on blank cells.  A program of ``d`` inputs keeps its data
    within its climb (``2 * d`` rows) above its copy row and one row below,
    and ``depth`` is the outer program's; the fall's ``|`` cells move the
    data marker south past both climbs.
    """
    (start,) = (point for point, char in sub.cells.items() if char == "<")
    left = min(x for x, _ in sub.cells)
    high = min(y for _, y in sub.cells)
    inner = (start[1] - high - 1) // 2
    turn = max(tail + 1, top + 5 + 2 * (depth + inner) + 4)
    for y in range(top + 5, turn):
        builder.put(-2, y, "|")
    builder.put(-2, turn, "\\")
    builder.put(start[0] - left, turn, "\\")
    for (x, y), char in sub.cells.items():
        builder.put(x - left, y - high + turn + 1, "/" if char == "<" else char)


def _b_tapemark_narrow(
    table: str, depth: int, weights: Sequence[int], swap_marker: str = "new"
) -> str:
    """Narrow layout: copy on a staircase, compares vertical, indices horizontal.

    ``table`` is painted at the essential inputs; ``weights`` has one stage
    per input, an ignored one crossing no ``|``.
    """
    builder = _Builder()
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
        row = first + _STAGE_ROWS * level
        weight = weights[level]
        # Column 8 clears the other arm's turn in column 7, even at weight 1.
        builder.stage(
            0, row, weight, _NARROW_STAGE, max(6, 8 - weight), swap_marker=swap_marker
        )
    # Correct the stages' shared horizontal displacement inside their columns.
    tail = first + _STAGE_ROWS * depth
    builder.put(0, tail, "\\")
    builder.put(depth + 1, tail, "\\")
    builder.put(depth + 1, tail + 1, "/")
    builder.row(0, tail + 1, "!+" + "|" * (depth - 1))
    return builder.render()


def b_tapemark(
    truth_table: str, width: int | None = None, *, swap_marker: str = "new"
) -> str:
    """Build a B-tapemark program computing ``truth_table``.

    The table is copied onto the blank grid one cell per row, the inputs
    walk the mark pointer to the row they name, and ``+`` prints the mark
    it ends on. When the wide layout exceeds ``width``, a staircase copies one
    entry per row and compact stages retain vertical comparisons. Both
    layouts have O(T) source and construction; narrow XOR2 needs nine columns.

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
    projected = input_weights(truth_table, depth)
    wide = _b_tapemark_program(
        truth_table, width, swap_marker=swap_marker, projected=projected
    )
    if width is not None:
        return wide
    candidates = [wide, *_closed_forms(truth_table, swap_marker, projected=projected)]
    if swap_marker == "new":
        if (two_d := _b_tapemark_2d(projected)) is not None:
            candidates.append(two_d)
        for rest, lead in _constant_halves(projected):
            candidates.append(
                _b_tapemark_program(truth_table, projected=rest, lead=lead)
            )
            candidates += _closed_forms(rest.table, projected=rest, lead=lead)
        candidates += _quarter_forms(projected)
    if (outputs := counted_outputs(truth_table, depth)) is not None:
        # Unit-weight stages address the answer by count of ones, so a
        # symmetric table copies depth + 1 answers instead of 2**depth.
        candidates.append(_b_tapemark_narrow(outputs, depth, (1,) * depth, swap_marker))
    # The closed forms and wide strip compete by area. See [ablations.area_default].
    default = min(candidates, key=grid_rank)
    return min(default, *candidates, key=balance_score) if balance else default


def _b_tapemark_program(
    truth_table: str,
    width: int | None = None,
    *,
    keep_full_narrow: bool = False,
    swap_marker: str = "new",
    projected: WeightedLookup | None = None,
    lead: _Lead | None = None,
) -> str:
    """Build the copied-table walk, retaining the former constant layout.

    ``lead`` (default dialect, no ``width``) exits one stage to a literal.
    """
    if projected is None:
        projected = input_weights(truth_table, _validate_truth_table(truth_table))
    weights, painted = projected
    depth = len(weights)
    # The table is copied at its essential inputs, and an ignored input's
    # stage crosses no ``|``: it still reads and still steps the pointer once,
    # so the climb and tail stay a stage per input.  A constant keeps all.
    full = tuple(1 << (depth - 1 - i) for i in range(depth))
    if not any(weights):
        painted, weights = truth_table, full
    builder = _wide_cells(painted, weights, swap_marker, lead)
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


def _wide_cells(
    painted: str, weights: Sequence[int], swap_marker: str, lead: _Lead | None
) -> _Builder:
    """Place the wide layout: ``painted`` copied in one row, a stage per weight."""
    size, depth = len(painted), len(weights)
    builder = _Builder()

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
        builder.stage(-1, 1 + _STAGE_ROWS * stage, weight, swap_marker=swap_marker)

    # A stage adds one to the pointer whichever way it branches, so the
    # walk overshoots the addressed row by one per stage but the first.
    tail = 1 + _STAGE_ROWS * depth
    builder.finish(tail, depth)
    if lead is not None:
        top = 1 + _STAGE_ROWS * lead[0]
        _lead_exit(
            builder, top, -1 + _RUN_COLUMN, tail, lead, depth - 1 - lead[0], depth
        )
    return builder


def _folded_stage_old(builder: _Builder, top: int, weight: int, run: int) -> int:
    """Place one folded stage for the ``old`` dialect; return the next top.

    The run owed is ``weight - 2`` (see :meth:`_Builder._stage_old`),
    snaking east from the shipped run's first column on the landing row
    and the blank rows inserted after row 3, so a segment holds ``run``
    cells to the shipped east extent; the funnel row is stage row 4's,
    past the inserted band.
    """
    total = max(0, weight - 2)
    segments = [run] * (total // run) + ([total % run] if total % run else [])
    inserted = max(0, 2 * len(segments) - 3) if segments else 0
    for offset, line in enumerate(_STAGE):
        builder.row(-1, top + offset + (inserted if offset >= 4 else 0), line)
    start, link = -1 + _RUN_COLUMN + 1, -1 + _RUN_COLUMN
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
    return top + _STAGE_ROWS + inserted


def _b_tapemark_folded(
    truth_table: str,
    copy: int,
    run: int,
    swap_marker: str = "new",
    *,
    projected: WeightedLookup | None = None,
    lead: _Lead | None = None,
) -> str:
    """Render :func:`_folded_cells`."""
    return _folded_cells(
        truth_table, copy, run, swap_marker, projected=projected, lead=lead
    ).render()


def _folded_cells(
    truth_table: str,
    copy: int,
    run: int,
    swap_marker: str = "new",
    *,
    projected: WeightedLookup | None = None,
    lead: _Lead | None = None,
) -> _Builder:
    """Build the copied-table walk with its long rows snaked into strips.

    The copy and the weight runs each act in one direction only (``|``
    moves the pointer with the beam), so ``copy`` entries go per westward
    row and at most ``run`` ``|`` per eastward row, each pair joined by a
    blank row back: the data table stays one row and the stages' arithmetic
    is unchanged.  A stage's runs take its rows 1 and 3, then blank rows
    inserted after row 3, which every beam crosses straight down.
    """
    if projected is None:
        projected = input_weights(truth_table, _validate_truth_table(truth_table))
    weights, painted = projected
    depth = len(weights)
    builder = _Builder()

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
    lead_top = top
    for stage, weight in enumerate(weights):
        if lead is not None and stage == lead[0]:
            lead_top = top
        if swap_marker == "old":
            top = _folded_stage_old(builder, top, weight, run)
            continue
        rows = [run] * (weight // run) + ([weight % run] if weight % run else [])
        rows = rows or [0]
        inserted = max(0, 2 * len(rows) - 4)
        for offset, line in enumerate(_STAGE):
            builder.row(-1, top + offset + (inserted if offset >= 4 else 0), line)
        start, link = -1 + _RUN_COLUMN + 1, -1 + _RUN_COLUMN
        for fold, length in enumerate(rows):
            row = top + 1 + 2 * fold
            for col in range(start, start + length):
                builder.put(col, row, "|")
            builder.put(start + length, row, "\\")
            if fold + 1 < len(rows):
                builder.put(start + length, row + 1, "/")
                builder.put(link, row + 1, "/")
                builder.put(link, row + 2, "\\")
            else:
                builder.put(start + length, top + 4 + inserted, "/")
        top += _STAGE_ROWS + inserted

    builder.finish(top, depth)
    if lead is not None:
        _lead_exit(
            builder, lead_top, _RUN_COLUMN, top, lead, depth - 1 - lead[0], depth
        )
    return builder


def _constant_halves(projected: WeightedLookup) -> list[tuple[WeightedLookup, _Lead]]:
    """Each constant half of the leading essential input, as a lookup and exit.

    The lookup weighs that input 0 over the other half; its stage exits to
    print the constant (:func:`_lead_exit`).
    """
    kept = [i for i, weight in enumerate(projected.weights) if weight]
    table, half = projected.table, len(projected.table) // 2
    constant = constant_span_test(table)
    found: list[tuple[WeightedLookup, _Lead]] = []
    for side in range(2 if len(kept) >= 2 else 0):
        if constant(side * half, (side + 1) * half):
            weights = tuple(
                0 if i == kept[0] else w for i, w in enumerate(projected.weights)
            )
            rest = WeightedLookup(weights, table[(1 - side) * half : (2 - side) * half])
            found.append((rest, (kept[0], side, table[side * half])))
    return found


def _closed_forms(
    table: str,
    swap_marker: str = "new",
    *,
    projected: WeightedLookup | None = None,
    lead: _Lead | None = None,
) -> list[str]:
    """Return the formula's folded strips (not constant)."""
    if projected is None:
        projected = input_weights(table, _validate_truth_table(table))
    depth = len(projected.weights)
    # A run row as wide as a copy row (3 per entry, less the stage's 12
    # columns west of it) won at n=7..10 in a full grid; below that the
    # stages' 7 rows apiece floor the height and runs go unfolded.
    # Folded, the width is 3 * copy + 13 and the height 2T / copy + 9n + 2
    # rows (measured n=6..10); the side is least where the width meets twice
    # the height, 3c^2 + (9 - 18n)c - 4T = 0.
    return [
        _b_tapemark_folded(
            table,
            copy,
            max(1, 3 * copy - 12),
            swap_marker,
            projected=projected,
            lead=lead,
        )
        for copy in _copies(len(table), depth)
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


def _constant_quarters(
    projected: WeightedLookup,
) -> list[tuple[WeightedLookup, int, int, WeightedLookup, _Lead]]:
    """Each constant quarter under the two leading essential inputs.

    Returns ``(rest, stage, side, inner, lead)``: the leading input's stage
    walks ``rest`` (its other half) and sends ``side`` into a program for
    ``inner``, that half, whose own stage ``lead`` exits to the constant.
    Tables with a constant half are left to :func:`_constant_halves`.
    """
    kept = [i for i, weight in enumerate(projected.weights) if weight]
    table, half = projected.table, len(projected.table) // 2
    constant = constant_span_test(table)
    if len(kept) < 3 or constant(0, half) or constant(half, 2 * half):
        return []
    found = []
    for side in range(2):
        inner = WeightedLookup(
            projected.weights[kept[0] + 1 :], table[side * half : (side + 1) * half]
        )
        weights = tuple(
            0 if i == kept[0] else w for i, w in enumerate(projected.weights)
        )
        rest = WeightedLookup(weights, table[(1 - side) * half : (2 - side) * half])
        found += [
            (rest, kept[0], side, inner_rest, lead)
            for inner_rest, lead in _constant_halves(inner)
        ]
    return found


def _quarter_forms(projected: WeightedLookup) -> list[str]:
    """Fold each constant quarter (:func:`_constant_quarters`) into strips.

    Both programs fold at the full table's copy lengths, so they share a
    width: within 0.5% of the least area over copy at n=10, 12 and 14.
    The second program's stages cost a stage block, so this wins only
    from n=14 and tends to three quarters.
    """
    forms = []
    for rest, stage, side, inner, lead in _constant_quarters(projected):
        for copy in _copies(len(projected.table), len(projected.weights)):
            run = max(1, 3 * copy - 12)
            cells = _folded_cells("", copy, run, projected=inner, lead=lead)
            forms.append(
                _b_tapemark_folded(
                    "", copy, run, projected=rest, lead=(stage, side, cells)
                )
            )
    return forms


def _copy_2d_grid(builder: _Builder, painted: str, rows: int, cols: int) -> None:
    """Place the 2D copy snake and its ``cols``-step bottom fold.

    ``rows`` is a power of two >= 4, so each half ends on an odd row: only
    odd rows test for a last turn.
    """
    half_r = rows // 2
    half_t = len(painted) // 2
    put = builder.put

    def put_row(y: int, row_bits: str, *, east: bool) -> None:
        for c, bit in enumerate(row_bits):
            base = 3 * c if east else 3 * (cols - 1 - c)
            put(base if east else base + 2, y, "*")
            put(base + 1, y, bit)
            if c + 1 < cols:
                put(base + 2 if east else base, y, "|")

    put(3 * cols, 0, "<")
    for r in range(half_r):
        y = 2 * r
        src_r = half_r - 1 - r
        bits = painted[half_t + src_r * cols : half_t + (src_r + 1) * cols]
        if r % 2 == 0:
            put_row(y, bits, east=False)
            put(-1, y, "/")
            put(-1, y + 1, "|")
            put(-1, y + 2, "\\")
        else:
            put_row(y, bits[::-1], east=True)
            if r + 1 < half_r:
                put(3 * cols - 1, y, "|")
                put(3 * cols + 1, y, "\\")
                put(3 * cols + 1, y + 1, "|")
                put(3 * cols + 1, y + 2, "/")

    # Fold the cols-step eastward shift inside 2*cols .. 3*cols below the grid.
    put(3 * cols + 2, rows - 2, "\\")
    put(3 * cols + 2, rows, "/")
    put(2 * cols - 1, rows, "/")
    put(2 * cols - 1, rows + 1, "\\")
    for off in range(cols):
        put(2 * cols + off, rows + 1, "|")
    put(3 * cols, rows + 1, "/")
    put(3 * cols, rows - 1, "\\")

    for idx in range(half_r):
        u = half_r - 1 - idx
        y = 2 * u + 1
        src_u = half_r - 1 - u
        bits = painted[src_u * cols : (src_u + 1) * cols]
        if idx % 2 == 0:
            put_row(y, bits, east=False)
            put(0, y, "|")
            put(-3, y, "\\")
            put(-3, y - 1, "|")
            put(-3, y - 2, "/")
        else:
            put_row(y, bits[::-1], east=True)
            if idx + 1 < half_r:
                put(3 * cols, y, "/")
                put(3 * cols, y - 1, "|")
                put(3 * cols, y - 2, "\\")


def grid_row_bits(m: int) -> int:
    """Return log2 of the 2D grid's rows for ``m`` essential inputs.

    Taller than square, since the stages already stack seven rows an input
    below the grid ([ablations.tall_grid_20261217]).
    """
    return (m + (3 * m).bit_length() - 1) // 2


def _exit_walk(
    builder: _Builder, at: tuple[int, int, int], tx: int, floor: int, half_r: int
) -> None:
    """Walk the last half_r steps south from ``(sx, cy)`` and print.

    ``at`` is ``(sx, sy, cy)``: the stage column, the first and the row past
    the last stage.  The walk climbs blank rows in column ``tx`` beside the
    stages, two columns further out when it would reach ``floor``, the row
    below the last climbing stage, unless the widened grid outweighs the
    half_r + 1 rows that saves (n=4); then it runs below them.
    """
    sx, sy, cy = at
    put = builder.put
    bottom = max(cy, sy + half_r + 2)
    top = bottom - half_r - 2
    if top < floor:
        tx += 2
    xs = [x for x, _ in builder.cells]
    low, high = min(xs), max(xs)
    top_y = min(y for _, y in builder.cells)
    beside = (max(high, tx + 1) - low + 1) * (bottom - top_y + 1)
    if beside >= (high - low + 1) * (cy + half_r + 2 - top_y):
        for off in range(half_r):
            put(sx, cy + off, "|")
        put(sx, cy + half_r, "+")
        put(sx, cy + half_r + 1, "!")
        return
    put(sx, cy, "\\")
    put(tx, cy, "/")
    put(tx, top, "/")
    put(tx + 1, top, "\\")
    for off in range(half_r):
        put(tx + 1, top + 1 + off, "|")
    put(tx + 1, bottom - 1, "+")
    put(tx + 1, bottom, "!")


def _b_tapemark_2d(projected: WeightedLookup) -> str | None:
    """Copy the table onto a 2D data grid so both snake directions write bits.

    Downward even rows (``y = 2r``) store the ``1``-half at ``x_data <= 0``;
    upward odd rows (``y = 2u + 1``) store the ``0``-half at ``x_data >= 1``.
    Row-selection stages walk ``data`` south, keeping stage runs ``O(sqrt T)``.
    Their long walks and the final half_r climb blank rows beside the stages
    before walking down, so the stack grows only by what does not fit there.
    """
    weights, painted = projected
    depth = len(weights)
    kept = [i for i, w in enumerate(weights) if w]
    m = len(kept)
    if m < 4:
        return None
    a = grid_row_bits(m)
    rows, cols = 1 << a, 1 << (m - a)
    half_r = rows // 2
    builder = _Builder()
    put = builder.put
    _copy_2d_grid(builder, painted, rows, cols)

    put(3 * cols, 1, "/")
    put(3 * cols, -1, "\\")
    shift_west = 2 * cols - 1 + depth
    sx = min(-4, 3 * cols - 1 - shift_west)
    for off in range(shift_west):
        put(3 * cols - 1 - off, -1, "|")
    put(sx, -1, "/")

    climb = 2 * depth + half_r
    sy_turn = rows + 2 + climb
    put(sx, sy_turn, "/")
    cx = sx - 1
    put(cx, sy_turn, "\\")
    for off in range(1, climb + 1):
        put(cx, sy_turn - off, "|")
    put(cx, sy_turn - climb - 1, "/")
    put(sx + 1, sy_turn - climb - 1, "\\")
    sx += 1
    sy = sy_turn - climb

    # Column ``tx`` clears every stage's east run.  A 0 side walking south
    # w > 2 climbs u blank rows there first, then walks down beside the
    # stages above: its stage grows w - 3 - u rows, not w - 2.  ``floor`` is
    # the first row below the last such walk.
    tx = sx + 10 + cols
    floor = sy

    def add_stage(y: int, weight_east: int = 0, weight_south: int = 0) -> int:
        nonlocal floor
        for off, line in enumerate(_STAGE):
            builder.row(sx, y + off, line)
        run_x = sx + 9
        u = min(weight_south - 3, y - floor)
        if u > 0:
            extra = weight_south - u - 3
            put(tx, y + 1, "/")
            put(tx, y - u, "/")
            put(tx + 1, y - u, "\\")
            for off in range(weight_south):
                put(tx + 1, y - u + 1 + off, "|")
            turn_x = tx + 1
            floor = y + 5 + extra
        else:
            for off in range(weight_east):
                put(run_x + off, y + 1, "|")
            turn_x = run_x + weight_east
            put(turn_x, y + 1, "\\")
            for off in range(weight_south):
                put(turn_x, y + 2 + off, "|")
            extra = max(0, weight_south - 2)
        if extra:
            for ry in (4, 5, 6):
                for rx in range(sx, sx + 9):
                    builder.cells.pop((rx, y + ry), None)
            builder.row(sx, y + 4 + extra, _STAGE[4])
            builder.row(sx, y + 5 + extra, _STAGE[5])
            builder.row(sx, y + 6 + extra, _STAGE[6])
        put(turn_x, y + 4 + extra, "/")
        return y + 7 + extra

    rank_of = {slot: k for k, slot in enumerate(kept)}
    cy = sy
    for level in range(depth):
        k = rank_of.get(level)
        if k is None:
            cy = add_stage(cy)
        elif k == 0:
            cy = add_stage(cy, weight_east=cols)
        elif k < a:
            cy = add_stage(cy, weight_south=1 << (a - 1 - k))
        else:
            cy = add_stage(cy, weight_east=1 << (m - 1 - k))

    _exit_walk(builder, (sx, sy, cy), tx, floor, half_r)
    return builder.render()


def b_tapemark_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    marker = request.options.text("swap_marker")
    if request.balance:
        return _program(request.table, swap_marker=marker, balance=True)
    return b_tapemark(request.table, request.width, swap_marker=marker)
