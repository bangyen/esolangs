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
the table by popcount for a symmetric table, whichever draws shorter.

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
the last level prints.  The two race on grid area, the lookup winning
ties. From thirteen inputs a lookup with too many painted cells
yields to a diagram or a spatial decision tree.

Size:
    At most 3max(2T, T + 3n + 4) cells through twelve inputs.
    The spatial tree uses at most 36T cells.
    n=4 parity: 63 chars, n=10 random 1847: 4,611 chars (both lookups).
    n=13 random 1847: 289,478 chars.
    A diagram costs four to seven columns a level and at most nine rows.
"""

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def _draw(lookup: WeightedLookup) -> str:
    """Draw ``lookup``; rows 1 and 2 are listed right to left."""
    top = "▶" + "═".join("◉" * (bit == "1") for bit in reversed(lookup.table)) + "╖"
    mid, low = ["┘"], [" "]
    for weight in lookup.weights:
        if weight:
            mid += ["◇", "╤", "═" * (weight - 1), "◉", "┬"]
            low += [" ", "┘", "─" * (weight - 1), "◉", "└"]
        else:
            mid.append("◇")
            low.append(" ")
    mid.append("┌┐◆▷")
    low.append("┘╚")
    right, left = "".join(mid)[::-1], "".join(low)[::-1]
    # Row 1 ends under the ``╖``; pad whichever side starts left of the other.
    shift = len(top) - len(right)
    pad = " " * max(0, shift)
    return "\n".join(
        (
            " " * max(0, -shift) + top,
            pad + right,
            (pad + left.rjust(len(right))).rstrip(),
        )
    )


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
        for fresh in (True, False):
            for order in orders:
                ids = {child: 2 * i for i, child in enumerate(order)}
                if fresh:
                    cost = {row: ids[child] for row, _, child in edges}
                elif len(children) == 1:  # 0 or 2 both merge: hi steps 1 to 2
                    cost = {row: bit for row, bit, _ in edges}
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


def _render(canvas: _Canvas) -> str:
    top = min(y for _, y in canvas)
    rows: dict[int, dict[int, str]] = {}
    for (x, y), ch in canvas.items():
        rows.setdefault(y - top, {})[x] = ch
    return "\n".join(
        "".join(row.get(x, " ") for x in range(max(row, default=-1) + 1))
        for row in (rows.get(y, {}) for y in range(max(rows) + 1))
    )


def _spatial_tree(table: str, n: int) -> str:
    """Fit two perpendicular exits in a rectangle split at its center."""
    steps = ((1, 0), (0, 1), (-1, 0), (0, -1))
    forks = "┤┴├┬"
    width, height = 6 << (n // 2), 6 << ((n + 1) // 2)
    canvas: _Canvas = {(width // 2 - 2, height // 2): "▶"}

    def branch(
        x: int, y: int, w: int, h: int, heading: int, lo: int, hi: int, value: int
    ) -> None:
        cx, cy = x + w // 2, y + h // 2
        dx, dy = steps[heading]
        if hi - lo == 1:
            tail = "◉" * ((int(table[lo]) - value) % 4) + "◆▷"
            for i, ch in enumerate(tail, -2):
                canvas[cx + i * dx, cy + i * dy] = ch
            return
        canvas[cx - dx, cy - dy] = "◇"
        canvas[cx, cy] = forks[heading]
        mid = (lo + hi) // 2
        exits = (0, 2) if dy else (1, 3)
        for bit, way in enumerate(exits):
            sx, sy = steps[way]
            child_width, child_height = (w // 2, h) if sx else (w, h // 2)
            left, top = x + child_width * (sx > 0), y + child_height * (sy > 0)
            distance = abs(left + child_width // 2 - cx) + abs(
                top + child_height // 2 - cy
            )
            for i in range(1, distance):
                canvas[cx + i * sx, cy + i * sy] = "─" if sx else "│"
            branch(
                left,
                top,
                child_width,
                child_height,
                way,
                lo if not bit else mid,
                mid if not bit else hi,
                bit,
            )

    branch(0, 0, width, height, 0, 0, len(table), 0)
    return _render(canvas)


def tubes(truth_table: str) -> str:
    """Build a Tubes program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    projected = input_weights(truth_table, n)
    candidates = [projected]
    symmetric = symmetric_lookup(projected)
    if symmetric is not None:
        candidates.append(symmetric)
    if n >= 13:
        paint_limit = len(truth_table) // n
        candidates = [
            candidate
            for candidate in candidates
            if candidate.table.count("1") <= paint_limit
        ]
    diagram = _diagram(truth_table)
    if not candidates:
        return diagram if diagram is not None else _spatial_tree(truth_table, n)
    lookup = min(map(_draw, candidates), key=len)
    if diagram is not None and grid_rank(diagram) < grid_rank(lookup):
        return diagram
    return lookup


def tubes_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return tubes(request.table)
