"""B-tapemark Boolean program generator: a copied table walked by weighted stages.

The table is copied onto the blank grid, one cell per row; each input's stage
walks the mark pointer by its weight when the bit is 0, and ``+`` prints the
mark it ends on.  Constant roots read all inputs into disposable marks and
print a literal answer without that walk. A symmetric table also races a
counted layout: unit-weight stages address one of n + 1 copied answers.

The default dialect copies the table onto a 2D data grid and stands the stages
beside it (:func:`_b_tapemark_beside`).  The ``swap_marker="old"`` dialect
rebuilds each stage around its own round-trip landing (see
:meth:`_Builder._stage_old`) and races one wide strip against closed-form
folded strips.

Size:
    Figures are measured on the default dialect (swap_marker='new').
    O(T) source and construction in every layout; the narrow XOR2 needs
    nine columns. n=8 and: 604 chars. Constants: 2n + 2 cells in one row.
    n=10 random 1847: 4,645 chars, a 38 x 131 grid (4,978 cells). The counted
    layout wins every symmetric table: n=10 parity: 748 chars.
    n=14 random 1847: 52,682 chars (53,354 cells);
    n=16 random 1847: 202,991 chars (204,970 cells).
    ``balance`` picks the grid's rows by the rendered side instead of area:
    n=10 random is 186 on a side.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from math import isqrt

from esolangs.generation.grid import grid_rank, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import rendered_side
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
    if width is not None:
        return _b_tapemark_program(truth_table, width, swap_marker=swap_marker)
    if swap_marker == "old":
        candidates = [
            _b_tapemark_program(truth_table, swap_marker=swap_marker),
            *_closed_forms(truth_table),
        ]
    else:
        # One input has no second to address a 2D grid; its two nonconstant
        # tables are symmetric.
        candidates = (
            [_b_tapemark_beside(_grid_lookup(truth_table, depth), balance=balance)]
            if depth > 1
            else []
        )
    if (outputs := counted_outputs(truth_table, depth)) is not None:
        # Unit-weight stages address the answer by count of ones, so a
        # symmetric table copies depth + 1 answers instead of 2**depth.
        candidates.append(_b_tapemark_narrow(outputs, depth, (1,) * depth, swap_marker))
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


def _wide_cells(painted: str, weights: Sequence[int], swap_marker: str) -> _Builder:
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
    return builder


def _folded_stage_old(builder: _Builder, top: int, weight: int, run: int) -> int:
    """Place one folded stage; return the next top.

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

    The 2D grid needs an input for each axis.
    """
    kept = essential_inputs(table, depth)
    if len(kept) == 1:
        kept = sorted((kept[0], int(kept[0] == 0)))
    return input_weights(table, depth, essential=kept)


def east_growth(weight: int) -> int:
    """Rows a ``0`` side walking ``weight`` east adds: six ``|`` every two."""
    return 2 * (-(-max(0, weight - 2) // 6))


def south_growth(weight: int) -> int:
    """Rows a ``0`` side walking ``weight`` south adds.

    Past four, the walk snakes down four columns and up three blank ones.
    """
    return max(0, min(weight - 2, -(-(weight + 8) // 4)))


def grid_shape(n: int, m: int, a: int) -> tuple[int, int]:
    """Return (width, height) over ``2**a`` grid rows, ``m`` of ``n`` inputs used."""
    stack = 7 * n + east_growth(1 << (m - a))
    stack += sum(south_growth(1 << k) for k in range(a - 1))
    stack += sum(east_growth(1 << k) for k in range(m - a))
    return 3 * (1 << (m - a)) + 14, max((1 << a) + 3, stack + 1)


def grid_row_bits(n: int, m: int, *, balance: bool = False) -> int:
    """Return log2 of the data grid's rows, least by its exact area.

    Priced by :func:`grid_shape`, nothing built; ``balance`` takes the least
    side first.
    """

    def cost(a: int) -> tuple[int, int]:
        width, height = grid_shape(n, m, a)
        return rendered_side(width, height) if balance else 0, width * height

    return min(range(2, max(3, m)), key=cost)


def _copy_grid(builder: _Builder, painted: str, rows: int, cols: int) -> None:
    """Place the copy snake: down the even rows, up the odd ones.

    ``rows`` is a power of two >= 4, so each half ends on an odd row: only
    odd rows test for a last turn.  The beam leaves eastward on row 1.
    """
    half_r, half_t, east = rows // 2, len(painted) // 2, 3 * cols
    put = builder.put

    def put_row(y: int, row_bits: str, *, eastward: bool) -> None:
        for c, bit in enumerate(row_bits):
            base = 3 * c if eastward else 3 * (cols - 1 - c)
            put(base if eastward else base + 2, y, "*")
            put(base + 1, y, bit)
            if c + 1 < cols:
                put(base + 2 if eastward else base, y, "|")

    put(east, 0, "<")
    for r in range(half_r):
        y = 2 * r
        start = half_t + (half_r - 1 - r) * cols
        bits = painted[start : start + cols]
        if r % 2 == 0:
            put_row(y, bits, eastward=False)
            put(-1, y, "/")
            put(-1, y + 1, "|")
            put(-1, y + 2, "\\")
        else:
            put_row(y, bits[::-1], eastward=True)
            if r + 1 < half_r:
                put(east - 1, y, "|")
                put(east + 1, y, "\\")
                put(east + 1, y + 1, "|")
                put(east + 1, y + 2, "/")

    # The cols-step eastward shift runs below the grid.
    put(east + 1, rows - 2, "\\")
    put(east + 1, rows, "/")
    put(2 * cols - 1, rows, "/")
    put(2 * cols - 1, rows + 1, "\\")
    for off in range(cols):
        put(2 * cols + off, rows + 1, "|")
    put(east, rows + 1, "/")
    put(east, rows - 1, "\\")

    for r in range(half_r):
        y = rows - 1 - 2 * r
        bits = painted[r * cols : (r + 1) * cols]
        if r % 2 == 0:
            put_row(y, bits, eastward=False)
            put(0, y, "|")
            put(-3, y, "\\")
            put(-3, y - 1, "|")
            put(-3, y - 2, "/")
        else:
            put_row(y, bits[::-1], eastward=True)
            if r + 1 < half_r:
                put(east, y, "/")
                put(east, y - 1, "|")
                put(east, y - 2, "\\")


def _beside_stage(builder: _Builder, x: int, y: int, east: int, south: int) -> int:
    """Place a stage nine columns wide whose ``0`` side walks ``east`` or ``south``.

    Both sides also step the pointer two rows south; the ``|`` on row 5,
    heading west, cancels their step east.  A long walk takes blank rows
    after row 3, whose column 7 carries the other side straight down.
    Returns the next stage's row.
    """
    put = builder.put
    grow = south_growth(south) if south else east_growth(east)
    for off, line in enumerate(_NARROW_STAGE):
        builder.row(x, y + off + (grow if off >= 4 else 0), line)
    put(x + 8, y + 1, "\\")
    put(x + 8, y + 4 + grow, "/")
    put(x + 1, y + 5 + grow, "|")
    top, bottom = y + 4, y + 3 + grow

    # Two steps fit the stage's own rows; a strip of six rides each pair.
    for off in range(min(east, 2)):
        put(x + 7 - off, y + 1, "|")
    for done in range(2, east, 6):
        row = top + (done - 2) // 3
        put(x + 8, row, "/")
        put(x, row, "/")
        put(x, row + 1, "\\")
        put(x + 8, row + 1, "\\")
        for off in range(min(6, east - done)):
            put(x + 1 + off, row + 1, "|")

    walk = [(x + 8, row) for row in range(y + 2, top)]
    if south > 4:
        put(x + 8, top, "/")
        put(x, top, "/")
        for col in (x, x + 2, x + 4):
            walk += [(col, row) for row in range(top + 1 + (col > x), bottom)]
            put(col, bottom, "\\")
            put(col + 1, bottom, "/")
            put(col + 1, top + 1, "/")
            put(col + 2 if col < x + 4 else x + 8, top + 1, "\\")
        walk += [(x + 8, row) for row in range(top + 2, bottom + 1)]
    else:
        walk += [(x + 8, row) for row in range(top, bottom + 1)]
    for col, row in walk[:south]:
        put(col, row, "|")
    return y + 7 + grow


def _b_tapemark_beside(projected: WeightedLookup, *, balance: bool = False) -> str:
    """Copy the table onto a 2D data grid and walk it from stages beside it.

    Even rows, copied downward, store the ``1``-half at ``x_data <= 0``; odd
    rows, copied upward, store the ``0``-half at ``x_data >= 1``.  The first
    used input picks the half, the next the row, the rest the column.  Stages
    write marks, so they work on blank cells east of the table; one walk west
    under the grid and one north through the blank even cells of column -2,
    which no beam of the copy crosses there, bring the pointer back.
    """
    weights, painted = projected
    depth = len(weights)
    m = len(painted).bit_length() - 1
    a = grid_row_bits(depth, m, balance=balance)
    rows, cols = 1 << a, 1 << (m - a)
    builder = _Builder()
    put = builder.put
    _copy_grid(builder, painted, rows, cols)

    left = 3 * cols + 2
    put(left - 1, 1, "|")
    y, half = 1, len(painted) // 2
    for weight in weights:
        # A row of the table is ``cols`` entries, one step south.
        south = weight // cols if cols <= weight < half else 0
        east = 0 if south else min(weight, cols)
        y = _beside_stage(builder, left, y, east, south)
    # The first and last stages' rows of one ``|`` carry the turns instead.
    floor = max(y - 1, rows + 2)
    builder.cells[left, 1] = "\\"
    del builder.cells[left, y - 1]
    put(left, floor, "/")
    for off in range(2 * cols):
        put(left - 1 - off, floor, "|")
    put(-2, floor, "\\")
    free = [*range(floor - 1, rows - 1, -1), *range(rows - 2, -1, -2)]
    for row, char in zip(free, "|" * (2 * depth - 2) + "+!", strict=False):
        put(-2, row, char)
    return builder.render()


def b_tapemark_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    marker = request.options.text("swap_marker")
    if request.balance:
        return _program(request.table, swap_marker=marker, balance=True)
    return b_tapemark(request.table, request.width, swap_marker=marker)
