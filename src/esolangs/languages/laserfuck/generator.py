"""LaserFuck Boolean program generator: a reader ring, then a decision tree.

The reader normalizes the input characters into cells 1..n; the tree tests them
with ``>#v)`` nodes, one row per *one* edge, and each leaf retires the cells
and adds ``+`` for a one.  Subtrees that agree become leaves, but equal
subtrees are never shared (the default build races :mod:`.shared`, which
does).  Input order stays the identity (see :func:`_laserfuck_pool`).  Without
a width the tree races the weighted linear-space lookup by area, and from eight
inputs a lookup that rewrites one chunk of cells a grid row (:mod:`._chunks`);
it is built only when its rows times 2n + 1 undercut the lookup, which keeps
generation O(T) and never skips a winner.  Inputs the table cannot tell apart
share one lookup weight
(:func:`~esolangs.generation.projection.counted_lookups`), so a symmetric table
presets n + 1 cells: n=10 majority 2,641 -> 1,096 chars.  Where the leading
inputs leave only two tables, one lookup finds which and a second starts on
that bit (:func:`_laserfuck_split`), and so on down a chain (three random
5-input tables xored: 14,184 -> 4,408 chars).  A table that at most 127 states
answer races a loop over the inputs (:func:`_laserfuck_walk`; two adjacent ones
at n=12: 5,681 -> 1,562 chars).  Constants without a width read into one cell,
zero it with a ring, then add their answer bit.

Size:
    Weighted lookup with two answers a cell, snaked to a width that
    minimizes area, or a chunk a row: 1.4T chars at n=14 random 1847;
    n=4 random 1847: 440 chars, n=5 random 1847: 608 chars, n=6 random 1847: 782 chars,
    n=10 random 1847: 2,749 chars. The
    counted lookup takes symmetric tables: n=8 and: 888 chars,
    n=16 and: 1,250 chars.
    Constants without a width use 2n+20+bit chars and 3(n+9+bit) cells;
    n=8 zero: 36 chars.
    Balanced: the snaked lookup, sized for a square (side 67 at n=7, 79 at
    n=8, 186 at n=12, random 4242).
    Where its area is smaller, the default build takes a shared route
    (:mod:`.shared`): narrow_automaton(16, 4, 1) 7,730 chars against 53,633.

Decisions:
    Constant subtrees fold in the tree, which wins sparse tables through
    six inputs (AND at n=6: 728 against 732 cells) and loses random ones
    (2.2x at n=8)
    ([ablations.tree_race_20261203]). Equal subtrees are not shared in the
    tree: a shared jump needs its own crossing rows.
    The narrowest-reader (width=1) layout is 13.1% shorter by length at n=4
    (random 1847) but triples the area (-225.9%), so it is not tried.  A
    greedy input order did not pay (measured in :func:`_laserfuck_pool`), so
    the identity order is built instead.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from itertools import zip_longest
from math import isqrt

from esolangs.generation.grid import grid_area, grid_rank, grid_width, narrowest_grid
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    essential_inputs,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_passes, walks
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.languages.laserfuck._chunks import chunk_splits, laserfuck_chunks
from esolangs.languages.laserfuck._layout import (
    MARGIN,
    _laserfuck_flip,
    _laserfuck_join,
    _laserfuck_rotate,
)
from esolangs.languages.laserfuck._reader import (
    _LASER_BIAS,
    _laserfuck_reader,
    _laserfuck_reader_candidates,
    _LaserReader,
)
from esolangs.runtime._program import Program

__all__ = ["laserfuck"]


def _arm(weight: int) -> str:
    """The steps of a taken arm: a negative weight's cell is 1, not -1."""
    return "--" * (weight < 0) + ">" * abs(weight)


def _laserfuck_weighted(lookup: str | WeightedLookup) -> str:
    """Index a table preset leftward, retiring each input before the next read.

    Normalizing by 49 gives -1 for zero and 0 for one. Zero takes the
    weighted arm and leaves its cell negative. One skips the arm and the
    straight path decrements its cell. Ignored bits always decrement.
    Reads start at the leftmost preset and the arms sum to T-1-row, so one
    step right lands on that answer's negative preset, past every cell the
    row read; a rewind instead costs T cells (16% of area at n=8).
    Only the selected cell becomes nonnegative.  Any weights do, so long as
    the table has one cell more than they sum to.
    """
    if isinstance(lookup, str):
        lookup = input_weights(lookup, _validate_truth_table(lookup))
    weights, truth_table = lookup
    line = _Line()
    line.presets(truth_table)
    line.reads(weights)
    line.straight(">++x")
    return line.render()


class _Line:
    """The unsnaked lookup: a read line, its arms a row below."""

    def __init__(self) -> None:
        """Start with the funnel, which lands the beam heading right."""
        self.rows = [list(" }}}"), list("|o^ "), list(" _  "), list("    ")]

    def straight(self, text: str, row: int = 0) -> None:
        """Extend one row, which defaults to the top."""
        self.rows[row].extend(text)

    def align(self) -> int:
        """Pad every row to the widest; return that column."""
        width = max(map(len, self.rows))
        for row in self.rows:
            row.extend(" " * (width - len(row)))
        return width

    def presets(self, truth_table: str) -> None:
        """Write the table leftward, -1 for a one and -2 for a zero."""
        self.straight(
            "".join(("-" if bit == "1" else "--") + "<" for bit in truth_table)
        )

    def reads(self, weights: tuple[int, ...]) -> None:
        """Read each input and walk its weight where it says."""
        for arm in weights:
            self.straight("," + "-" * (_LASER_BIAS + (arm >= 0)))
            if not arm:
                self.straight("-")
                continue
            # The straight path needs a decrement slot even at weight one.
            run = _arm(arm)
            gap = max(1, len(run) - 1)
            at = self.align()
            self.straight("#v)-" + " " * (gap - 1) + "}")
            self.straight(" }" + run + " " * (gap - len(run) + 1) + "^", 1)
            assert len(self.rows[0]) == len(self.rows[1]) == at + gap + 4

    def fork(self, state: int) -> None:
        """Test the answer under the pointer; move ``state`` on for a one.

        The two paths each run right to the first unused cell, the only zero
        past the answer, so the pointer is the same whichever cell it left.
        A negative ``state`` moves on for a zero's sake instead.
        """
        self.straight(">+")
        at = self.align()
        # ``#v)`` sends the zero's cell, still nonzero, down two rows.
        self.straight("#v)-}>#/)")
        self.straight(" " * 4 + "^  {", 1)
        self.straight("}-}>#/)", 2)
        self.rows[2][at:at] = " "
        self.straight(" " * 3 + "^  {", 3)
        self.straight(">" * max(-state, 0))
        self.straight(">" * max(state, 0), 2)
        self.align()
        self.straight("}")
        self.straight("^", 2)

    def render(self) -> str:
        """Join the rows, dropping the unused ones."""
        text = ["".join(row).rstrip() for row in self.rows]
        return "\n".join(text).rstrip("\n")


def _laserfuck_split(splits: Sequence[SplitLookup]) -> str:
    """Index a bit, then walk the next table on it without a read, and so on.

    Each table is preset a cell right of the one before it in the walk: that
    unused cell is where both walks of the bit end, and the next's reads
    start (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    line = _Line()
    line.presets(splits[-1].second.table)
    for split in reversed(splits):
        line.straight("<")
        line.presets(split.first.table)
    start = 0
    for split in splits:
        cut = max(i for i, weight in enumerate(split.first.weights) if weight) + 1
        line.reads(split.first.weights[start:cut])
        line.fork(split.state)
        start = cut
    line.reads(splits[-1].second.weights[start:])
    line.straight(">++x")
    return line.render()


type _Box = tuple[int, int, dict[tuple[int, int], str]]


def _boxed(code: str, at: int = 0) -> tuple[_Box, int]:
    """Lay brainfuck out from ``code[at]`` to its ``]``; return the end too.

    A box is entered and left heading right on its top row.  A loop's is
    ``}#v)``: a nonzero cell turns back into the ``v``, runs the body a row
    down, and returns underneath to the ``}``; a zero goes on past it.
    """
    width, height, cells = 0, 1, dict[tuple[int, int], str]()
    while at < len(code) and code[at] != "]":
        if code[at] != "[":
            cells[0, width] = code[at]
            width, at = width + 1, at + 1
            continue
        (inner, rows, body), at = _boxed(code, at + 1)
        end = width + 3 + inner
        for column, char in enumerate("}#v)"):
            cells[0, width + column] = char
        cells[1, width + 2] = "}"
        for (row, column), char in body.items():
            cells[row + 1, width + 3 + column] = char
        cells[1, end] = "v"
        cells[rows + 1, end], cells[rows + 1, width] = "{", "^"
        width, height, at = end + 1, max(height, rows + 2), at + 1
    return (width, height, cells), at


def _laserfuck_walk(found: Machine, used: set[int], n: int) -> str:
    """Run a state machine (:func:`~esolangs.generation.tape_walk.walk_passes`).

    Every cell left nonnegative is printed, so all but the answer's end at -1;
    ``+-`` makes a zero answer count as written.
    """
    # A dropped byte is drained: nonnegative, it would be printed.
    passes = walk_passes(found, used, n, drop="[-]")
    code = ">>>>" + passes + walk_answer(found) + "+-" + ">-" * 4
    (_, _, body), _ = _boxed(cancelled(code) + "x")
    cells = {(row, column + 4): char for (row, column), char in body.items()}
    funnel = (" }}}", "|o^", " _")
    for row, line in enumerate(funnel):
        cells.update({(row, at): char for at, char in enumerate(line) if char != " "})
    return _render_cells(cells)


#: A preset's depth for its answer, or for the answers to a last read of 0 and
#: 1.  That read adds one for a 0, so a pair's depth indexes 0, 0, 1, 1, 0,
#: where every pair of answers is a pair of neighbours.
_DEPTH = {"1": 1, "0": 2, "00": 1, "01": 2, "11": 3, "10": 4}
#: Entered heading right on a last read held as -1 or 0.  A 0 drops, so it
#: alone adds one to the answer cell; three zero tests then follow, and what is
#: left is 1 or 0 after adding two.  Mirrored, it is entered heading left.
_PAIR_PICK = (
    "#v)->v",
    " }>+ }#v)x",
    "  x)v#+{",
    "    }+#v)+x",
    "       }++x",
)
#: The most essential inputs for which one answer a cell still races.
_SINGLE_ANSWERS = 6
#: The fewest essential inputs for which a chunk a row (:mod:`._chunks`) races.
_CHUNKED_FROM = 8
_PAIR_SPAN = max(map(len, _PAIR_PICK))
_MIRROR = str.maketrans("{}", "}{")


def _render_cells(grid: dict[tuple[int, int], str]) -> str:
    """Join sparse cells into lines, every row of them holding one."""
    rows: list[dict[int, str]] = [{} for _ in range(max(r for r, _ in grid) + 1)]
    for (r, c), ch in grid.items():
        rows[r][c] = ch
    return "\n".join(
        "".join(cells.get(c, " ") for c in range(max(cells) + 1)) for cells in rows
    )


def _snake_width(run: int, rows: int, *, square: bool) -> int:
    """Return the width for ``run`` cells snaked around ``rows`` fixed rows.

    A row holds ``width - 4`` cells of the run, so the area is least near
    ``4 + sqrt(4*run/rows)``: within 0-8% of the best width on random tables
    at n=4..13 ([ablations.paired_answers]).  ``square`` solves for a
    width of ``CELL_ASPECT`` times the height instead.
    """
    if not square:
        return 4 + isqrt(4 * run // rows)
    half = CELL_ASPECT * rows // 2
    return 4 + half + isqrt(half * half + CELL_ASPECT * run)


def _laserfuck_snaked(
    lookup: str | WeightedLookup, *, paired: bool = True, square: bool = False
) -> str:
    """Snake a weighted lookup into an ``O(sqrt T)``-wide rectangle.

    ``paired`` keeps two answers a cell: the reads but the last walk as in
    ``_laserfuck_weighted``, on half the cells, and the last is held beside
    the cell they land on to pick one of its answers.  That needs two
    essential inputs, the last of weight 1 and the rest even.  Otherwise it
    is ``_laserfuck_weighted``, folded.
    """
    if isinstance(lookup, str):
        lookup = input_weights(lookup, _validate_truth_table(lookup))
    weights, truth_table = lookup
    span = 2 if paired else 1
    last = max(i for i, weight in enumerate(weights) if weight)
    arms = [weight // 2 for weight in weights[:last]] if paired else weights
    table_ops = "".join(
        "-" * _DEPTH[truth_table[i : i + span]] + "<"
        for i in range(0, len(truth_table), span)
    )
    # The run is the table, its arms and a 51-cell bias an input; each arm
    # adds about three fixed rows and the paired read four.  The small tables
    # that race one answer a cell do better charging ignored reads too.
    run = len(table_ops) + len(truth_table) // span - 1 + 51 * len(weights)
    rows = 3 * sum(map(bool, arms)) + 4 if paired else 3 * len(arms)
    width = max(_PAIR_SPAN + 3 if paired else 0, _snake_width(run, rows, square=square))

    grid: dict[tuple[int, int], str] = {}
    for r, line in enumerate((" }}}v", "|o^ ", " _  ")):
        for c, ch in enumerate(line):
            if ch != " ":
                grid[r, c] = ch
    row, col, direction = 3, 5, 1
    grid[3, 4] = "}"

    def turn() -> None:
        """Run to the edge ahead and enter the next row."""
        nonlocal row, col, direction
        edge = width - 3 if direction == 1 else 0
        grid[row, edge] = "v"
        row += 1
        direction = -direction
        grid[row, edge] = "}" if direction == 1 else "{"
        col = edge + direction

    def emit_snake(ops: str) -> None:
        nonlocal col
        i = 0
        while i < len(ops):
            room = (width - 3) - col if direction == 1 else col
            if not room:
                turn()
                continue
            piece = ops[i : i + room]
            for k, ch in enumerate(piece):
                grid[row, col + direction * k] = ch
            i += len(piece)
            col += direction * len(piece)

    emit_snake(table_ops)
    for arm in arms:
        emit_snake("," + "-" * (_LASER_BIAS + (arm >= 0)))
        if not arm:
            emit_snake("-")
            continue
        if direction == 1 and col > width - 8:
            turn()
        if direction == -1:
            turn()
        for k, ch in enumerate("#v)-"):
            grid[row, col + k] = ch
        grid[row, width - 2] = "}"
        grid[row, width - 1] = "v"
        row += 1
        grid[row, col + 1] = "}"
        col += 2
        emit_snake(_arm(arm))
        if direction == -1:
            turn()
        grid[row, width - 2] = "^"
        row += 1
        grid[row, width - 1] = "{"
        col, direction = width - 2, -1

    if not paired:
        emit_snake(">++x")
        return _render_cells(grid)
    emit_snake("," + "-" * (_LASER_BIAS + 1))
    for _ in weights[last + 1 :]:
        # An ignored read goes on the cell before, which is never an answer.
        emit_snake("<," + "-" * (_LASER_BIAS + 2) + ">")
    if not 0 <= col + direction * (_PAIR_SPAN - 1) < width:
        turn()
    grid.update(
        (
            (row + r, col + direction * c),
            ch if direction == 1 else ch.translate(_MIRROR),
        )
        for r, line in enumerate(_PAIR_PICK)
        for c, ch in enumerate(line)
        if ch != " "
    )
    return _render_cells(grid)


@dataclass
class _LaserTree:
    runs: list[list[tuple[int, str]]]
    upright: list[str]
    #: Programs by reader and placement: all a width decides.
    placed: dict[tuple[_LaserReader, bool, bool], str] = field(default_factory=dict)

    @property
    def span(self) -> int:
        return len(self.upright[0])

    @cached_property
    def turned(self) -> list[str]:
        return _laserfuck_rotate(self.upright)

    @cached_property
    def flipped(self) -> list[str]:
        return _laserfuck_flip(self.upright)


class _LaserGrid:
    def __init__(self) -> None:
        self.cells: list[list[str]] = []

    def _row(self, row: int) -> list[str]:
        if len(self.cells) <= row:
            self.cells.extend([] for _ in range(row + 1 - len(self.cells)))
        return self.cells[row]

    def put(self, row: int, col: int, char: str) -> None:
        """Write one cell, growing the ragged grid to reach it.

        Extends by the whole shortfall at once: per-element appends were
        1.8M calls, the hot path of a six-input build.
        """
        line = self._row(row)
        # The layout fills each row left to right, so a column is never
        # already in range and this always extends.
        if len(line) <= col:  # pragma: no branch
            line.extend(" " * (col + 1 - len(line)))
        line[col] = char

    def put_run(self, row: int, col: int, text: str) -> None:
        """Write a whole run of cells, growing the ragged grid to reach it.

        Going through :meth:`put` a character at a time dominated six-input
        builds; the run is blank-free, so a slice assignment loses nothing.
        """
        line = self._row(row)
        if len(line) < col:
            line.extend(" " * (col - len(line)))
        line[col : col + len(text)] = text

    def render(self) -> str:
        lines = ["".join(line).rstrip() for line in self.cells]
        while lines and not lines[-1]:
            lines.pop()  # pragma: no cover - the grid ends on content
        return "\n".join(lines)


class _TreeEmitter:
    r"""Lays the decision tree as ``(column, text)`` runs, one row per *one* edge.

    The tree is built as its own block, then placed straight, rotated, or
    mirrored beneath the reader by :func:`_laserfuck_attach_tree`.
    A node is ``>#v)``: ``#``
    skips the ``v`` going in, ``)`` tests the cell; a zero continues on the
    row, a one turns back onto ``v`` and drops to a ``\`` on a fresh row.
    Rows are blank-free runs (``><-+``, ``x``, ``>#v)``, ``\``) filled left to
    right.  A row is appended exactly when a ``one`` edge creates it, so
    ``len(rows)`` is the next index.
    """

    def __init__(self, truth_table: str, n: int) -> None:
        self.table = truth_table
        self.n = n
        self.ids = subtree_ids(truth_table)
        self.rows: list[list[tuple[int, str]]] = [[]]

    def leaf(
        self, depth: int, first: int, row: int, col: int, skipped: int = 0
    ) -> None:
        """Sweep the cells, then ``+`` for a one answer and ``x``.

        Inputs sit in cells 1..n, cell 0 at zero, so a zero answer needs no
        code.  Sweep all ``n`` cells from cell ``n`` down or an unconsumed one
        prints beside the answer.  A cell the path consumed (bit ``b``) takes
        ``-`` x ``b + 1``; one with no test (``skipped`` bit set: an equal-
        halves step, or a level past ``depth``) takes a flat two ``-``, which
        retires either value.  See [ablations.sized_leaf_retirement]: the
        balanced route uses this tree at every n, 17-21% area on random
        tables at n=10..12, 18-19% on parity (seeds 1, 7).
        """
        n = self.n
        run = ">" * (n - depth) + "--<" * (n - depth)
        for level in range(depth, 0, -1):
            bit = (first >> (n - level)) & 1
            run += "-" * (2 if skipped >> (level - 1) & 1 else bit + 1) + "<"
        run += "+" if self.table[first] == "1" else ""
        self.rows[row].append((col, run + "x"))

    def emit(
        self, depth: int, first: int, row: int, col: int, skipped: int = 0
    ) -> None:
        """Lay one row span, entered at ``(row, col)`` going right."""
        n = self.n
        if depth == n:
            self.leaf(depth, first, row, col, skipped)
            return
        below = self.ids[depth + 1]
        place = first >> (n - depth)
        if below[2 * place] == below[2 * place + 1]:
            # Equal halves (an ignored input, a repeat): the input is still
            # read, so step the pointer past its cell, but test nothing.
            self.rows[row].append((col, ">"))
            self.emit(depth + 1, first, row, col + 1, skipped | 1 << depth)
            return
        self.rows[row].append((col, ">#v)"))
        self.emit(depth + 1, first, row, col + 4, skipped)  # zero carries on
        drop = len(self.rows)
        self.rows.append([(col + 2, "\\")])  # a one comes down the 'v' column
        self.emit(depth + 1, first + 2 ** (n - depth - 1), drop, col + 3, skipped)


def _laserfuck_tree(truth_table: str, n: int) -> _LaserTree:
    """Emit the decision-tree runs and their padded upright block."""
    tree = _TreeEmitter(truth_table, n)
    tree.emit(0, 0, 0, 0)
    rows = tree.rows
    span = max(col + len(text) for marks in rows for col, text in marks)
    upright = [_laserfuck_join(marks).ljust(span) for marks in rows]
    return _LaserTree(rows, upright)


def _laserfuck_attach_tree(
    grid: _LaserGrid,
    reader: _LaserReader,
    tree: _LaserTree,
    *,
    straight: bool,
    vertical_tree: bool,
) -> None:
    """Place the tree straight, rotated, or hanging beneath its reader."""
    margin = MARGIN
    reader_rows, reader_exit_row, reader_exit_col = reader
    if vertical_tree:
        entry = margin + len(tree.upright) - 1
        exit_col = margin + reader_exit_col
        top = len(reader_rows)
        if entry < exit_col:
            grid.put(reader_exit_row, exit_col, "v")
            grid.put(top, exit_col, "/")
            grid.put(top, entry, "v")
            top += 1
        else:
            grid.put(reader_exit_row, entry, "v")
        for offset, line in enumerate(tree.turned):
            grid.put_run(top + offset, margin, line)
    elif straight:
        # Laid from the runs, not from the padded rows: the tree is a
        # staircase, so ``upright`` is mostly blanks, and a blank is
        # re-padded by the next run on its row (or ``rstrip``ed off the
        # end) rather than written.
        for offset, marks in enumerate(tree.runs):
            for col, text in marks:
                grid.put_run(
                    reader_exit_row + offset, margin + reader_exit_col + col, text
                )
    else:
        flipped = tree.flipped
        entry = len(flipped[0].rstrip()) - 1
        # A narrow reader can leave the beam further left than the tree is
        # wide, and the tree would run off the western edge.  Turning down
        # further to the right costs nothing but the blank cells it crosses,
        # so the fall column is pushed out to wherever the tree needs it.
        fall = max(margin + reader_exit_col, margin + entry + 1)
        # The reader is sized to its last occupied row (a flat block's
        # return leg or a rotated block's foot), so clearance is its height.
        top = len(reader_rows)
        grid.put(reader_exit_row, fall, "v")
        for offset, line in enumerate(flipped):
            grid.put_run(top + offset, fall - 1 - entry, line)
        grid.put(top, fall, "/")


def _laserfuck_build(
    truth_table: str,
    width: int | None = None,
    *,
    vertical_tree: bool = False,
    tree: _LaserTree | None = None,
) -> str:
    r"""Build one LaserFuck program, placing inputs in stream order.

    The laser starts at ``o`` with a random heading, so a mirror funnel
    (``|``/``^``/``_`` plus two ``}`` on the row above) sends every heading
    to the top row moving right, into the reader and then the tree (see
    the ring reader and :func:`_laserfuck_tree`). Rows scale
    with the number of *one* edges, and the all-zeros path is one line.

    A subtree whose rows all agree becomes a leaf.  A flat two ``-``
    retires either value (0 -> -2, 1 -> -1), and the sweep covers all
    ``n`` cells, since an unconsumed one sits at 0 or 1 and would print
    beside the answer.

    LaserFuck prints the tape when the last laser dies, in decimal, skipping
    negative cells.  Cell (0, 0) is left blank deliberately -- a ``\\xff``
    there would select byte mode.

    ``width`` bounds the columns.  When the flat reader will not fit,
    :func:`_laserfuck_rotate` stands it on end; below the width the *tree*
    needs, the grid comes out as wide as the tree.

    Under a width, the admitted readers are all built, plus the upright
    placement the pool keeps for at most eight entries, and the
    least-area program that fits wins.  Ranking readers by their own
    (height, span) box instead picks wider programs, because a reader's
    height adds to the program's while its span often does not (the
    width-path picks cost 16.0% of area at n=3 against the flat reader,
    measured in the 2026-10-18 area re-audit); ranking by the box
    itself is worse still (+38% of area when raced naively).  Most of
    that cost is the upright placement never being raced when the
    first build already fits, so it is a candidate here.  When no
    candidate fits, the first admitted reader's build is returned, so
    the pool's fallbacks see exactly today's build.  Ties keep the
    (height, span) order of :func:`_laserfuck_reader_candidates`, the
    upright placement last.
    """
    n = _validate_truth_table(truth_table)
    if tree is None:
        tree = _laserfuck_tree(truth_table, n)
    if width is None or vertical_tree:
        reader = _laserfuck_reader(n, width, vertical_tree=vertical_tree)
        return _laserfuck_assemble(reader, tree, width, vertical_tree=vertical_tree)
    candidates = _laserfuck_reader_candidates(n)
    fitting = [item for item in candidates if MARGIN + item.span + 2 <= width]
    if not fitting:
        fallback = min(candidates, key=lambda item: item.span)
        return _laserfuck_assemble(fallback.reader, tree, width)
    builds = [_laserfuck_assemble(item.reader, tree, width) for item in fitting]
    if len(truth_table) <= 8:
        upright = _laserfuck_reader(n, width, vertical_tree=True)
        builds.append(_laserfuck_assemble(upright, tree, width, vertical_tree=True))
    fits = [program for program in builds if grid_width(program) <= width]
    return min(fits, key=grid_area) if fits else builds[0]


def _laserfuck_assemble(
    reader: _LaserReader,
    tree: _LaserTree,
    width: int | None,
    *,
    vertical_tree: bool = False,
) -> str:
    """Place one reader and the tree on a grid and render the program."""
    # Carry straight on into the tree if the width allows reader + tree
    # end to end; otherwise mirror it and hang it underneath (a '/' faces
    # the beam left, so no return row is needed).
    straight = width is None or MARGIN + reader.exit_col + tree.span + 1 <= width
    key = reader, straight, vertical_tree
    if key in tree.placed:
        return tree.placed[key]
    grid = _LaserGrid()
    _laserfuck_funnel(grid)
    # The rings go on rows 0 and 1; the beam leaves them still moving right
    # with the pointer on cell 0.
    for offset, text in enumerate(reader.rows):
        for index, char in enumerate(text):
            if char != " ":
                grid.put(offset, MARGIN + index, char)
    _laserfuck_attach_tree(
        grid, reader, tree, straight=straight, vertical_tree=vertical_tree
    )
    program = tree.placed[key] = grid.render()
    return program


_FUNNEL = ((0, 1, "}"), (0, 2, "}"), (1, 0, "|"), (1, 1, "o"), (1, 2, "^"), (2, 1, "_"))


def _laserfuck_funnel(grid: _LaserGrid) -> None:
    """Draw the start funnel: every heading ends up on row 0 moving right.

    Cell (0, 0) stays blank so the tape dumps in decimal rather than byte mode.
    """
    for row, col, char in _FUNNEL:
        grid.put(row, col, char)


def laserfuck(truth_table: str, width: int | None = None) -> str:
    """Build a LaserFuck program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first); the table length implies ``n``.
    :func:`_laserfuck_build` is the construction; this is the race over
    tree placements around it (:func:`_laserfuck_pool`).  A width is applied to
    every candidate, not the winner: the reader's orientations and the tree's
    placement already trade rows against columns, so the narrowest program is
    often not the shortest.
    """
    n = _validate_truth_table(truth_table)
    if width is not None:
        return _laserfuck_pool(truth_table, width)
    default = _laserfuck_default(truth_table, n)
    # The default build races the shared route by area; ties keep the default.
    from esolangs.languages.laserfuck.shared import _FUNNEL as _SHARED_FUNNEL
    from esolangs.languages.laserfuck.shared import shared_laserfuck

    shared = shared_laserfuck(truth_table, grid_area(default) // len(_SHARED_FUNNEL))
    if shared is not None and grid_area(shared) < grid_area(default):
        return shared
    return default


def _laserfuck_default(
    truth_table: str, n: int, *, tree: _LaserTree | None = None
) -> str:
    if (constant := constant_output(truth_table)) is not None:
        # Overwrite one cell while reading, then drain it before the dump.
        # The zeroing ring removes the last ASCII digit without a second cell.
        top = " }}" + "," * n + "}-#/)" + ("+" if constant == "1" else "") + "x"
        middle = "|o^" + " " * n + "^  {"
        return top + "\n" + middle + "\n _"
    # The lookup races at every arity: at n=6 random it is 1,659 cells
    # against the tree's 4,576; the tree still wins n <= 3.
    weighted = min(_laserfuck_lookups(truth_table, n), key=grid_rank)
    # Every tree path ends in a full-depth leaf run of at least 2n+1
    # cells, so the tree's area is at least rows*(2n+1).  Building it
    # only below the lookup's area keeps generation O(T).
    if _tree_rows(truth_table, n) * (2 * n + 1) >= grid_area(weighted):
        return weighted
    tree_program = _laserfuck_pool(truth_table, None, tree=tree)
    return min(weighted, tree_program, key=grid_rank)


def _laserfuck_lookups(truth_table: str, n: int) -> list[str]:
    """Return every lookup layout that races for a nonconstant table."""
    projected = input_weights(truth_table, n)
    lookups = [_laserfuck_weighted(projected)]
    essential = sum(map(bool, projected.weights))
    # One answer a cell wins some tables through six inputs; a lone input has
    # no pair of cells to walk.
    if essential <= _SINGLE_ANSWERS:
        lookups.append(_laserfuck_snaked(projected, paired=False))
    if essential > 1:
        lookups.append(_laserfuck_snaked(projected))
    lookups += map(
        _laserfuck_split, chained_lookups(projected, lambda lookup: len(lookup.table))
    )
    for shared, low, answers in signed_sums(projected):
        counted = WeightedLookup(shared, answers)
        # Interchangeable inputs share a weight ([ablations.counted_weights]):
        # a symmetric table presets essential + 1 cells, not 2^essential.
        lookups += [
            _laserfuck_weighted(counted),
            _laserfuck_snaked(counted, paired=False),
        ]
        # Two answers a cell need the last read alone to weigh an odd unit:
        # paired on a shared digit, 01001001 reads row 0 as 1.
        last = max(i for i, weight in enumerate(counted.weights) if weight)
        odd = [i for i, weight in enumerate(counted.weights) if weight % 2]
        if not low and odd == [last]:
            lookups.append(_laserfuck_snaked(counted))
    lookups += [
        _laserfuck_walk(found, used, n) for found, used in walks(truth_table, n)
    ]
    if essential >= _CHUNKED_FROM:
        lookups += [
            laserfuck_chunks(truth_table, n, split) for split in chunk_splits(essential)
        ]
    return lookups


def _tree_rows(truth_table: str, n: int) -> int:
    """Return the tree block's row count: one plus each reached test node."""
    ids = subtree_ids(truth_table)
    rows, stack = 1, [(0, 0)]
    while stack:
        depth, place = stack.pop()
        if depth == n:
            continue
        below = ids[depth + 1]
        if below[2 * place] == below[2 * place + 1]:
            # Equal halves step past the input along the zero child only.
            stack.append((depth + 1, 2 * place))
        else:
            rows += 1
            stack.extend(((depth + 1, 2 * place), (depth + 1, 2 * place + 1)))
    return rows


def _laserfuck_pool(
    truth_table: str,
    width: int | None,
    *,
    tree: _LaserTree | None = None,
    primary: str | None = None,
) -> str:
    """Return the best candidate over tree placements.

    Input order stays the identity: a node is ``>#v)``, which steps the pointer
    and tests the cell under it, so a reorder changes what every node tests; a
    greedy order saved 0% at n=6..8 (40 random tables) and at most 4.3% at n<=4.
    """
    n = _validate_truth_table(truth_table)
    if tree is None:
        tree = _laserfuck_tree(truth_table, n)
    best = (
        _laserfuck_build(truth_table, width, tree=tree) if primary is None else primary
    )
    if width is not None and grid_width(best) > width:
        # Move the start funnel above the computation, reclaiming its three
        # reserved columns. Two '/' turns enter its first heading setter.
        best = _laserfuck_raise_funnel(best)
        # Turning the staircase upright costs O(T log T) padding in general;
        # this bounded fallback keeps the full family O(T).
        if grid_width(best) > width and len(truth_table) <= 8:
            candidate = _laserfuck_build(
                truth_table, width, vertical_tree=True, tree=tree
            )
            if grid_width(candidate) > width:
                candidate = _laserfuck_raise_funnel(candidate)
            best = narrowest_grid(best, candidate)
    if width is not None and len(truth_table) <= 4 and grid_width(best) > max(width, 4):
        return _laserfuck_four_columns(truth_table)
    return best


def _laserfuck_four_columns(table: str) -> str:
    """Return a four-column vertical reader and tree for at most two inputs."""
    n = _validate_truth_table(table)
    cells: dict[tuple[int, int], str] = {}

    def vertical(row: int, col: int, text: str) -> int:
        for offset, char in enumerate(text):
            cells[row + offset, col] = char
        return row + len(text)

    # The original heading funnel enters a separate vertical read column.
    for row, col, char in (*_FUNNEL, (0, 3, "v"), (3, 3, "{"), (3, 2, "v")):
        cells[row, col] = char
    end = vertical(4, 2, (">," + "-" * _LASER_BIAS) * n + "<" * n)

    def select(row: int, one_column: int) -> int:
        vertical(row, 2, ">#" + ("}" if one_column == 3 else "{") + "(")
        cells[row + 2, one_column] = "v"
        return row + 4

    def leaves(row: int, base: int) -> int:
        first = select(row, 3)
        ends = []
        for bit, col in enumerate((2, 3)):
            index = base + bit
            bits = format(index, f"0{n}b")
            cleanup = "".join("-" * (int(value) + 1) + "<" for value in bits[::-1])
            # Touch cell zero even when its answer is zero; retire input cells.
            cleanup += "+" * (table[index] == "1") + "+-x"
            ends.append(vertical(first, col, cleanup))
        return max(ends)

    if n == 1:
        leaves(end, 0)
    else:
        zero = select(end, 1)
        stop = leaves(zero, 0)
        # The root's one arm bypasses both zero-arm leaves in column one.
        cells[stop + 1, 1] = "}"
        cells[stop + 1, 2] = "v"
        leaves(stop + 2, 2)
    return "\n".join(
        "".join(cells.get((row, col), " ") for col in range(4)).rstrip()
        for row in range(max(row for row, _ in cells) + 1)
    )


def _laserfuck_raise_funnel(program: str) -> str:
    """Move startup above the computation, reclaiming its three reserved columns."""
    rows = program.splitlines()
    shifted = [line[MARGIN:] for line in rows]
    entry = len(shifted[0]) - len(shifted[0].lstrip())
    route = " " * entry + "/" + " " * (2 - entry) + "/"
    return "\n".join([" }}v", "|o^", " _", route, *shifted])


def balance_laserfuck(table: str) -> str:
    """Compare reader fits, tree placements, funnel fits and the square snake."""
    n = _validate_truth_table(table)
    margin = MARGIN
    events = {1, 4}
    tree = _laserfuck_tree(table, n)
    default = _laserfuck_default(table, n, tree=tree)
    span = tree.span
    for candidate in _laserfuck_reader_candidates(n):
        exit_column = candidate.reader.exit_col
        events.update((margin + candidate.span + 2, margin + exit_column + span + 1))
    boundaries = sorted(events)
    widths = set(boundaries)
    measured: dict[int, str] = {}
    for start, stop in zip_longest(boundaries, boundaries[1:]):
        form = measured[start] = _laserfuck_build(table, start, tree=tree)
        # Reader and tree geometry is fixed within this interval. Only the
        # source's own fit can switch its startup funnel or narrow fallback.
        spans = {grid_width(form), grid_width(_laserfuck_raise_funnel(form))}
        widths.update(
            span for span in spans if start < span and (stop is None or span < stop)
        )
    # Local: a module-level import changes the dump's callable keys.
    from esolangs.generation.wrap import balance_score

    square = (
        [_laserfuck_snaked(table, square=True)]
        if len(essential_inputs(table, n)) > 1
        else []
    )
    return min(
        default,
        *square,
        *(
            _laserfuck_pool(table, width, tree=tree, primary=measured.pop(width, None))
            for width in sorted(widths)
        ),
        key=balance_score,
    )


def laserfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return balance_laserfuck(request.table)
    return laserfuck(request.table, request.width)
