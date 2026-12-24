"""Tubes Boolean program generator: the table in memory, indexed by pointer moves.

Row 0 writes the lookup table right to left into memory row 0, a ``◉`` per
1 entry and a ``═`` (memory pointer one cell right) between entries, so the
pointer ends on entry 0.  ``╖`` drops the pointer to memory row 1, and row 1
runs left through one gadget per input. ``◇`` reads the bit, and ``╤`` sends
a 1 left with a memory move, then ``w - 1`` ``═`` cells reach a fresh 0.
A 0 goes down around a plain detour. ``◉`` on both arms makes the cell 1,
which takes the merging ``┬`` left. A weight-0 input is a bare ``◇``.
``╚`` lifts the pointer onto the indexed entry, and ``◆`` prints it.

The weights are the essential inputs' binary place values, or 1 each with
the table by popcount for a symmetric table, whichever draws shorter.  Inputs
the table cannot tell apart otherwise share a weight, the table by a count a
class: the even inputs' count above the odd ones' at n=10 is 210 chars
against 1,805 ([ablations.class_weights]).

Halves: where the leading inputs leave only two tables, one lookup finds
which and a second steps on that bit (:func:`_split`).

Plane: from 64 entries the table can instead fill a block of memory R
rows by C columns, written by a snake of R code rows; high inputs move the
pointer down a row per C of weight and low inputs right, so the unary
moves are about R + C cells, not T (:func:`_plane`).  A cell can hold two
rows as 0 to 3: the last input then picks one after the climb, and a 14-row
decoder beside it prints either (:func:`_decode_pair`).

Diagram: the quasi-reduced diagram (:func:`subtree_ids`) flows east, one
level per input, while no level holds more than three subtables.  Memory
holds the current subtable's id; a dispatcher (``╪`` splits 0 east, 1
south, 2 north) sends each id to its lane, whose double exit steps onto
the read cell. ``◇`` and ``┬`` split the bit, each edge sets its child's
id, and a bus merges every edge back onto one path.  Pieces route by the
cell's parity, so a bus merges only even ids: two children are 0 and 2,
set on a fresh cell or on the read cell (0 or 1), whichever is narrower.
Three children write 0..2 on a fresh cell, merge on the zero cell after
it and turn west once (``╛``) onto the id.  Every path reads every input;
the last level prints.

Walk: a table few states answer is walked, the state being the function
pointer's lane and the memory pointer counting the inputs, three rows a state
(:mod:`.walk`): n=12 two adjacent ones 132 cells against 752.  Two numbers' bits
are read first, then walked in step: a < b 573 -> 364 cells.

All race on grid area, the lookup winning ties.

Size:
    At most 3max(2T, T + 3n + 4) cells.
    n=4 parity: 63 chars (lookup); n=10 random 1847: 1,751 chars,
    n=13 random 1847: 12,009 chars (both planes).
    A plane is R + 2 rows: its widest snake row, gadget columns and climb.
    A diagram costs four to seven columns a level and at most nine rows.
"""

from itertools import product

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    SplitLookup,
    WeightedLookup,
    input_weights,
    signed_sums,
    split_lookups,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.tubes.walk import paired_walk, walk
from esolangs.runtime._program import Program


def _writes(table: str) -> str:
    """Write ``table`` right to left, ending on entry 0."""
    return "═".join("◉" * (bit == "1") for bit in reversed(table))


def _walk(weights: tuple[int, ...]) -> tuple[str, str]:
    """Return the two rows that index by ``weights`` and lift, entry last.

    The beam enters at the right end heading left.  A 0 moves its input's
    weight; one ``◉`` more after a read, and a 1 does, as a negative weight
    wants.
    """
    mid, low = ["┘"], [" "]
    for weight in weights:
        if weight:
            if weight < 0:
                mid.append("◇")
                low.append(" ")
            mid += ["◇" if weight > 0 else "◉", "╤"]
            low += [" ", "┘"]
            mid += ["═" * (abs(weight) - 1), "◉", "┬"]
            low += ["─" * (abs(weight) - 1), "◉", "└"]
        else:
            mid.append("◇")
            low.append(" ")
    mid.append("┌┐◆▷")
    low.append("┘╚")
    right, left = "".join(mid)[::-1], "".join(low)[::-1]
    return right, left.rjust(len(right))


def _draw(lookup: SignedSum) -> str:
    """Draw ``lookup``; rows 1 and 2 are listed right to left."""
    top = "▶" + _writes(lookup.outputs) + "╖"
    right, left = _walk(lookup.weights)
    # Row 1 ends under the ``╖``; pad whichever side starts left of the other.
    shift = len(top) - len(right)
    pad = " " * max(0, shift)
    return "\n".join(
        (
            " " * max(0, -shift) + top,
            pad + right,
            (pad + left).rstrip(),
        )
    )


def _split(split: SplitLookup) -> str:
    """Index a bit, then step on it into a second table written below it.

    The first lookup lifts onto its entry and stops.  The second table is
    written two memory rows down from there and the pointer goes back, so
    both arms of the bit's ``┬`` move from a known column: a fresh row,
    ``state`` apart (:func:`~esolangs.generation.projection.split_lookups`).
    """
    cut = max(i for i, weight in enumerate(split.first.weights) if weight) + 1
    top = "▶" + _writes(split.first.table) + "╖"
    mid, low = _walk(split.first.weights[:cut])
    # Drop the print: the lift turns left, then down column ``down``.
    mid = "┌─" + mid[2:]
    # ``down`` leaves two columns for the way back up.
    down = max(2, len(top) - len(mid))
    canvas: _Canvas = {}
    _put(canvas, down + len(mid) - len(top), 0, top)
    _put(canvas, down, 1, mid)
    _put(canvas, down, 2, low.rstrip())
    canvas[(down, 2)] = "│"
    for y in (3, 4):
        canvas[(down, y)] = "║"
    size = len(split.second.table)
    written = "└" + _writes(split.second.table) + "┐"
    _put(canvas, down, 5, written)
    turn = down + len(written) - 1
    # Back to entry 0's column, then two memory rows up onto the bit.
    back = "╙" + "─" * (turn - down + 1 - size) + "═" * (size - 1) + "┘"
    _put(canvas, down - 1, 6, back)
    canvas[(down - 1, 5)] = "║"
    _put(canvas, down - 2, 4, "┌┐")
    for y in (5, 6):
        canvas[(down - 2, y)] = "│"
    _put(canvas, down - 2, 7, "└─┬")
    # Each arm steps to its own column, three memory rows down: a fresh 0,
    # whose ``┤`` takes both down.
    zero = size - 1 - max(-split.state, 0)
    one = size - 1 - max(split.state, 0)
    merge = down + 1 + max(zero, one)
    _put(canvas, down + 1, 7, ("═" * zero).ljust(merge - down - 1, "─") + "┐")
    _put(canvas, down, 12, "└" + ("═" * one).ljust(merge - down - 1, "─") + "┤")
    for y in (8, 9, 10):
        canvas[(down, y)] = canvas[(merge, y)] = "║"
    for x in (down, merge):
        canvas[(x, 11)] = "│"
    mid, low = _walk(split.second.weights[cut:])
    _put(canvas, merge + 1 - len(mid), 13, mid)
    _put(canvas, merge + 1 - len(low), 14, low.rstrip())
    left = min(x for x, _ in canvas)
    return _render({(x - left, y): ch for (x, y), ch in canvas.items() if ch != " "})


type _Canvas = dict[tuple[int, int], str]
#: (row, bit read, child) for each edge of a level.
type _Edges = list[tuple[int, int, int]]


def _put(canvas: _Canvas, x: int, y: int, text: str) -> None:
    for i, ch in enumerate(text):
        canvas[(x + i, y)] = ch


def _dispatch(
    canvas: _Canvas, x: int, y: int, ids: list[int]
) -> tuple[int, dict[int, int]]:
    """Enter at ``(x, y)`` heading east; return the dispatch column and lanes.

    Lanes sit on row 0 for id 0, 2 for 1 and -2 for 2.  A path arriving
    below row 0 climbs column ``x``; ``╪`` entered from below still sends
    0 east and 2 north, so only three ids need a column of their own.
    """
    if not y:
        canvas[(x, 0)] = "═" if ids == [0] else "╪"
    else:
        for row in range(1, y):
            canvas[(x, row)] = "│"
        canvas[(x, y)] = "┘"
        # One id means one node a level up, whose flat merge leaves y at 0.
        if ids == [0, 2]:
            canvas[(x, 0)] = "╪"
        else:
            canvas[(x, 0)] = "┌"
            x += 1
            canvas[(x, 0)] = "╪"
    lanes = {0: 0}
    if 1 in ids:
        canvas[(x, 1)] = "│"
        canvas[(x, 2)] = "╘"
        lanes[1] = 2
    if 2 in ids:
        canvas[(x, -1)] = "│"
        canvas[(x, -2)] = "╒"
        lanes[2] = -2
    return x, lanes


def _merge(
    canvas: _Canvas, edges: _Edges, flat: set[int], b: int
) -> tuple[dict[int, int], int, int]:
    """Set each child's id and merge the edges; return the ids and exit.

    ``b`` is the branch column, where the read cell holds the bit.  Rows
    in ``flat`` ignore their input.  A bus joins rows on a cell even for
    every path; the exit heads east with the pointer on the id.
    """
    children = list(dict.fromkeys(child for _, _, child in edges))
    if len(children) > 2:
        ids = {child: i for i, child in enumerate(children)}
        cost = {row: ids[child] for row, _, child in edges}
        fresh = True
    else:
        orders = [children, children[::-1]] if len(children) == 2 else [children]
        options: list[
            tuple[tuple[int, int], int, dict[int, int], dict[int, int], bool]
        ] = []
        # A lone child costs nothing on a fresh cell, so no read cell beats it.
        for fresh in (True, False)[: len(children)]:
            for order in orders:
                ids = {child: 2 * i for i, child in enumerate(order)}
                if fresh:
                    cost = {row: ids[child] for row, _, child in edges}
                else:
                    cost = {row: (ids[child] - bit) % 4 for row, bit, child in edges}
                key = (max(cost.values()), sum(cost.values()))
                options.append((key, len(options), ids, cost, fresh))
        _, _, ids, cost, fresh = min(options)
    if fresh:
        for row, bit, _ in edges:
            canvas[(b, row)] = "╘" if bit else "╤"
        for row in flat:
            canvas[(b, row)] = "═"
            del canvas[(b, row + 1)]
            del cost[row + 1]
    zero = "═" if len(children) > 2 else ""
    width = max(cost.values())
    for row, count in cost.items():
        _put(canvas, b + 1, row, ("◉" * count).ljust(width, "─") + zero)
    bus = b + 1 + width + len(zero)
    top, bottom = min(cost), max(cost)
    if top == bottom and not zero:
        return ids, bus, top
    for row in range(top, bottom + 1):
        canvas[(bus, row)] = "┤" if row in cost else "│"
    canvas[(bus, top)] = "┐"
    if not zero:
        canvas[(bus, bottom)] = "┴"
        return ids, bus + 1, bottom
    canvas[(bus, bottom + 1)] = "╛"
    _put(canvas, bus - 1, bottom + 1, "┌")
    _put(canvas, bus - 1, bottom + 2, "└─")
    return ids, bus + 1, bottom + 2


def _diagram(truth_table: str) -> str | None:
    """The diagram, or None if a level holds more than three subtables."""
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    canvas: _Canvas = {(0, 0): "▶"}
    level = {ids[0][0]: 0}
    x, y = 1, 0
    d = 0
    while True:
        if len(level) > 3:
            return None
        below = ids[d + 1]
        children: dict[int, tuple[int, int]] = {}
        for k, node in enumerate(ids[d]):
            children.setdefault(node, (below[2 * k], below[2 * k + 1]))
        x, lanes = _dispatch(canvas, x, y, sorted(level.values()))
        edges: _Edges = []
        for node, ident in sorted(level.items(), key=lambda item: item[1]):
            row = lanes[ident]
            zero, one = children[node]
            _put(canvas, x + 1, row, "◇┬")
            canvas[(x + 2, row + 1)] = "└"
            edges += [(row, 0, zero), (row + 1, 1, one)]
        if d == n - 1:
            for row, bit, leaf in edges:
                _put(canvas, x + 3, row, "◉" * ((leaf - bit) % 4) + "◆▷")
            return _render(canvas)
        flat = {lanes[i] for node, i in level.items() if len(set(children[node])) == 1}
        level, x, y = _merge(canvas, edges, flat, x + 2)
        d += 1


def _plane_hi(canvas: _Canvas, x: int, y: int, w: int) -> int:
    """Draw a high input heading down from ``(x, y)``; return its last row.

    ``╢`` sends a 0 down its double arm, landing ``w`` rows down on a fresh
    0 that takes ``┤`` down; a 1 detours left and ``◉`` makes it 2, which
    takes ``┤`` down from the side.
    """
    canvas[(x, y)] = "◇"
    if not w:
        return y
    k = max(w - 1, 1)
    canvas[(x, y + 1)] = "╢"
    canvas[(x - 1, y + 1)] = "┌"
    for i in range(k):
        canvas[(x, y + 2 + i)] = "║" if w > 1 else "│"
        canvas[(x - 1, y + 2 + i)] = "│" if i else "◉"
    canvas[(x, y + 2 + k)] = "┤"
    canvas[(x - 1, y + 2 + k)] = "└"
    return y + 2 + k


def _plane_lo(canvas: _Canvas, x: int, y: int, w: int) -> int:
    """Draw a low input heading east from ``(x, y)``; return its last column.

    The mirror of :func:`_plane_hi`: a 0 moves right ``w``, a 1 detours up.
    """
    canvas[(x, y)] = "◇"
    if not w:
        return x
    k = max(w - 1, 1)
    canvas[(x + 1, y)] = "╧"
    canvas[(x + 1, y - 1)] = "┌"
    for i in range(k):
        canvas[(x + 2 + i, y)] = "═" if w > 1 else "─"
        canvas[(x + 2 + i, y - 1)] = "─" if i else "◉"
    canvas[(x + 2 + k, y)] = "┴"
    canvas[(x + 2 + k, y - 1)] = "┐"
    return x + 2 + k


def _pairings(table: str) -> list[tuple[int, bool, list[int]]]:
    """Return the six ways to hold two rows a cell, as 0 to 3.

    After ``k`` increments the second answer is 1 at 0 and 1, and the first
    at 3 and 0: a pair is a window of the cycle 0011.  ``swap`` exchanges
    the two answers.
    """
    rows = [table[i : i + 2] for i in range(0, len(table), 2)]
    out = []
    for k, swap in product(range(3), (False, True)):
        cell = {
            pair[:: -1 if swap else 1]: (v - k) % 4
            for v, pair in enumerate(("11", "01", "00", "10"))
        }
        out.append((k, swap, [cell[row] for row in rows]))
    return out


#: The paired decoder in columns 1 to 3 right of the climb, from row 2: the
#: upper lane tells 0 and 1 from 2 and 3, the lower adds 1 and does the same.
_DECODER = (
    " ┌┐│",
    " ◆◉│",
    " ▷◉│",
    " ┌┼╡",
    " ◆◉│",
    " ▷◆│",
    "  ▷│",
    "  ┌╛",
    "  ◉ ",
    " ┌┼┐",
    " ◉◆◉",
    " ◉▷◆",
    " ◆ ▷",
    " ▷  ",
)


def _decode_pair(canvas: _Canvas, x: int, k: int, *, swap: bool) -> None:
    """Draw the last read and the decoder right of a climb in column ``x``.

    The climb arrives at row 1 on the pair.  A ``═`` steps onto the next cell
    to read the last input, whose splitter steps back on either side.  Each
    lane's ``┼`` sends 0 and 3 one way, 1 and 2 the others.
    """
    canvas[(x, 1)] = "◉" if k else "│"
    _put(canvas, x, 0, "┌" + ("◉" if k == 2 else "─") + "═┐")
    for row, text in enumerate(_DECODER, 1):
        for col, ch in enumerate(text):
            if ch != " ":
                canvas[(x + col, row)] = ch
    canvas[(x + 3, 1)] = "◇"
    if swap:
        canvas[(x + 3, 2)] = "◉"


def _plane(lookup: WeightedLookup, cols: int, *, paired: bool = False) -> str | None:
    """Write ``lookup`` as a block of ``cols`` columns; None if it cannot.

    ``paired`` cells hold two rows each, and the last input is read at the
    top, so it must be essential.

    Entry ``(hi, lo)`` sits at memory ``(cols-1-lo, rows-1-hi)``, written
    by a snake whose rows alternate direction.  The reader starts one row
    below the block: each high input's 0 moves down ``w // cols`` cells, in
    columns of gadgets left of the snake, then each low input's 0 moves
    right ``w`` along a band under it, and a climb of ``rows`` lands on the
    entry.  Only fresh cells are landed on.
    """
    size = len(lookup.table)
    weights = lookup.weights
    if paired:
        if weights[-1] != 1:
            return None
        size //= 2
        weights = tuple(w // 2 for w in weights[:-1])
    rows = size // cols
    # Below 64 entries no plane won any of 200 random tables at n=5.
    if size < 64 >> paired or rows < 2 or rows % 2 or size & (size - 1):
        return None
    last = max((i for i, w in enumerate(weights) if w >= cols), default=-1)
    high = [w // cols for w in weights[: last + 1]]
    low = weights[last + 1 :]
    # High gadgets fill columns of rows - 2 cells; the last may take one more.
    columns: list[list[int]] = [[]]
    used = 0
    for w in high:
        h = 1 if not w else 3 + max(w - 1, 1)
        if used + h > rows - 2 and columns[-1]:
            columns.append([])
            used = 0
        columns[-1].append(w)
        used += h
    if used > rows - 1 or any(h > 1 and h + 3 > rows for h in high):
        return None
    canvas: _Canvas = {}
    paint = [int(bit) for bit in lookup.table]
    k, swap = 0, False
    if paired:
        k, swap, paint = min(
            _pairings(lookup.table),
            key=lambda choice: max(
                sum(choice[2][i : i + cols]) for i in range(0, size, cols)
            ),
        )
    entries = [
        [paint[(rows - 1 - y) * cols + cols - 1 - x] for x in range(cols)]
        for y in range(rows)
    ]
    right = cols + max(map(sum, entries))
    for y, row_cells in enumerate(entries):
        cells = "═".join("◉" * cell for cell in row_cells[:: 1 - 2 * (y % 2)])
        cells = cells.ljust(right - 1, "─")
        if y % 2 == 0:
            _put(canvas, 0, y, ("└" if y else "▶") + cells + "╖")
        else:
            end = "╓" if y < rows - 1 else "─"
            _put(canvas, 0, y, end + cells[::-1] + "┘")
    # The return column climbs from the snake's end; each later one from
    # the bottom of the column before.
    x, y = -1, rows - 1
    canvas[(x, y)] = "└"
    for n_col, column in enumerate(columns):
        for row in range(1, y):
            canvas[(x, row)] = "│"
        canvas[(x, 0)] = "┐"
        x -= 1
        canvas[(x, 0)] = "╓" if not n_col else "┌"  # ╓ steps onto the scratch
        y = 0
        for w in column:
            y = _plane_hi(canvas, x, y + 1, w)
        if n_col < len(columns) - 1:
            _put(canvas, x - 2, y + 1, "└─┘")
            x, y = x - 2, y + 1
    for row in range(y + 1, rows + 1):
        canvas[(x, row)] = "│"
    canvas[(x, rows + 1)] = "└"
    for w in low:
        x = _plane_lo(canvas, x + 1, rows + 1, w)
    for col in range(x + 1, max(right + 1, x + 2)):
        canvas[(col, rows + 1)] = "─"
    x = max(right + 1, x + 2)
    canvas[(x, rows + 1)] = "╜"
    for row in range(2, rows + 1):
        canvas[(x, row)] = "║"
    if paired:
        _decode_pair(canvas, x, k, swap=swap)
    else:
        canvas[(x, 1)] = "◆"
        canvas[(x, 0)] = "▷"
    left = min(cx for cx, _ in canvas)
    return _render({(cx - left, cy): ch for (cx, cy), ch in canvas.items()})


def _render(canvas: _Canvas) -> str:
    top = min(y for _, y in canvas)
    rows: dict[int, dict[int, str]] = {}
    for (x, y), ch in canvas.items():
        rows.setdefault(y - top, {})[x] = ch
    return "\n".join(
        "".join(row.get(x, " ") for x in range(max(row, default=-1) + 1))
        for row in (rows.get(y, {}) for y in range(max(rows) + 1))
    )


def tubes(truth_table: str) -> str:
    """Build a Tubes program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    projected = input_weights(truth_table, n)
    candidates = [SignedSum(projected.weights, 0, projected.table)]
    symmetric = symmetric_lookup(projected)
    if symmetric is not None:
        candidates.append(SignedSum(symmetric.weights, 0, symmetric.table))
    else:
        candidates += signed_sums(projected)
    diagram = _diagram(truth_table)
    lookup = min(map(_draw, candidates), key=len)
    planes = (
        _plane(projected, 1 << k, paired=paired)
        for paired in (False, True)
        for k in range(1, len(projected.table).bit_length())
    )
    found = machine(truth_table)
    walked = None if found is None else walk(found, n)
    # Two inputs leave the held walk no way back between its reads.
    pairs = paired_walk(truth_table, n) if n >= 4 and n % 2 == 0 else None
    halves = map(_split, split_lookups(projected, lambda stage: len(stage.table)))
    for other in (
        *(p for p in planes if p is not None),
        diagram,
        walked,
        pairs,
        *halves,
    ):
        if other is not None and grid_rank(other) < grid_rank(lookup):
            lookup = other
    return lookup


def tubes_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return tubes(request.table)
