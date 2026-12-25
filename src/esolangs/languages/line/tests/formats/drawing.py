"""Draw any Line program, loops too; the generator draws only its own shapes."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from esolangs.languages.line.generator.layout import (
    _FORWARD,
    Node,
    _op_segments,
    _rotate,
    _turn_left,
    _turn_right,
)
from esolangs.languages.line.generator.render import (
    _UNIT,
    Canvas,
    _arrowhead,
    _check_unit,
)
from esolangs.raster import png


@dataclass
class _Cursor:
    y: int
    x: int
    heading: tuple[int, int]
    strokes: list[list[tuple[int, int]]] = field(default_factory=list)
    _current: list[tuple[int, int]] = field(default_factory=list)
    # Every pixel drawn so far, shared by reference with every `branch()`
    # child so `_layout`'s drift guard sees sibling and trunk ink.  `None`
    # turns tracking off, for `_subtree_extent`'s dry runs.
    occupied: set[tuple[int, int]] | None = None

    def __post_init__(self) -> None:
        self._current = [(self.y, self.x)]

    def advance(self, direction: tuple[int, int], steps: int = 1) -> None:
        for _ in range(steps):
            self.y += direction[0]
            self.x += direction[1]
            self._current.append((self.y, self.x))
        self.heading = direction

    def emit_op(self, op: str, count: int = 1) -> None:
        """Emit one opcode's kink, all legs rotated onto the heading at entry.

        The heading is frozen at the opcode's start: a diagonal jog is not a
        cardinal heading, and the wiki shows the same orientation before and
        after.  ``count`` merges consecutive ``+``/``-`` (:func:`_layout` counts them).
        """
        entry_heading = self.heading
        for rel_dir, run in _op_segments(op, count):
            self.advance(_rotate(rel_dir, entry_heading), run)
        self.heading = entry_heading

    def branch(self) -> tuple[_Cursor, _Cursor]:
        """Split into two cursors (taken / not-taken) at the current point.

        The T-branch of ``Lineanim9.png``: right when the cell is zero, left otherwise.
        """
        self.finish()
        right = _Cursor(
            self.y, self.x, _turn_right(self.heading), occupied=self.occupied
        )
        left = _Cursor(self.y, self.x, _turn_left(self.heading), occupied=self.occupied)
        return right, left

    def finish(self) -> None:
        if len(self._current) > 1:
            self.strokes.append(self._current)
            if self.occupied is not None:
                self.occupied.update(self._current)
        self._current = [(self.y, self.x)]


def _guard_return(
    cursor: _Cursor, legs: list[tuple[tuple[int, int], int]]
) -> list[tuple[tuple[int, int], int]] | None:
    """``legs`` if they clear existing ink, else None.

    Drift guard, real mode only: the construction never reads ink, so
    anything it did not reserve must be caught, not drawn through.  This is
    what fired on the ring wrapping into a long run drawn before the fork,
    now reserved by `_stem_len`.  Endpoints (body tip, stem merge) are
    legitimate ink.
    """
    occupied = cursor.occupied
    assert occupied is not None
    cells = _leg_cells((cursor.y, cursor.x), legs)
    return None if any(c in occupied for c in cells[1:-1]) else legs


def _draw_loop_back(
    cursor: _Cursor,
    target: Node,
    entries: dict[int, tuple[tuple[int, int], tuple[int, int]]],
    plan: _Plan,
    *,
    measuring: bool,
) -> None:
    """Draw the ``goto`` loop-back to ``target`` from the cursor's current point.

    Raises :exc:`ValueError` when no loop-back can be constructed: the
    target must be an ancestor ``?`` fork whose body chain the ``goto``
    ends (the shape a compiled loop produces).  Never draws a reconnection
    through ink.
    """
    # Flush this stroke into `occupied` so the loop-back sees it.
    cursor.finish()
    # Return path (:func:`_loop_return_legs`), drawn in measuring
    # mode too so extents contain it and ancestors reserve room --
    # this is what makes nesting unbounded.  The target is in
    # `entries` for any compiled graph; a subtree measured alone
    # lacks its outermost fork, which the caller's frame draws.
    legs = None
    if id(target) in entries:
        legs = _loop_return_legs((cursor.y, cursor.x), target, entries, plan)
    if legs is not None and cursor.occupied is not None:
        legs = _guard_return(cursor, legs)
    if legs is not None:
        for direction, length in legs:
            cursor.advance(direction, length)
        cursor.finish()
        return
    if measuring:
        # Target outside this measured subtree: the owner draws it.
        return
    # Target not an ancestor fork, or the body's end off its own
    # box -- a hand-built graph, or a compiled body whose tail sits
    # inside the box (see `_loop_return_legs`).  Never draw a
    # reconnection through ink.
    raise ValueError(
        "loop-back could not be constructed for this goto -- its "
        "target must be an ancestor '?' fork whose body chain the "
        "goto ends (the shape a compiled loop produces); see "
        "_loop_return_legs for the geometric premises"
    )


# Grid cells (`_UNIT` pixels each) a loop-back keeps from unrelated ink.
# Abutting strokes rasterize into one ribbon and `lattice.star`'s
# off-centre rays read the neighbour as a spurious 3-lit `"fork"`.  At 0,
# every `TestStrokeSeparation` program develops adjacency (up to 76 cells);
# at 1 none does, and the output-asserting suites do not catch it.
_CLEARANCE = 1


def _leg_cells(
    start: tuple[int, int], legs: list[tuple[tuple[int, int], int]]
) -> list[tuple[int, int]]:
    """Return the cells walked by ``legs`` from ``start``."""
    cells = [start]
    y, x = start
    for (dy, dx), length in legs:
        for _ in range(length):
            y, x = y + dy, x + dx
            cells.append((y, x))
    return cells


# Floor on the stem `_layout` walks into a `?` node's branch point; a
# loop-back lands inside it at `_RETURN_STEM_T`, so the landing diagonal
# must fit.  A fork whose body loops back gets a longer stem
# (:func:`_stem_len`).
_STEM_LEN = 10


# Loop-back's final diagonal leg, in cells (6 = 120px, longer than
# `lattice.star`'s 15px probe).  Must be diagonal: a cardinal approach is
# perpendicular to the stem and lights the T signature `_classify` calls
# `"fork"`, so the extractor reads a branch instead of a jump; a diagonal
# lights a non-perpendicular third direction, `"merge"`, which `find_merge`
# rescues into a `goto` (`addition.png` reconnects the same way).  Must be
# longer than the probe: too short and the merge point reads `"straight"`.
_DIAGONAL_APPROACH = 6


# Floor on a fork arm's run before content, on top of what
# :func:`_arm_spacing` measures from real subtree extent (arms used to be
# sized by fork count, blind to ink).  Lowered 20 -> 5 after a sweep at
# 20/8/5/3/2/1 all extracted and executed correctly.
_BRANCH_SPACING = 5


# Corridor a loop-back needs to pass an arm: one stroke cell plus
# `_CLEARANCE` each side.  :func:`_arm_spacing` reserves one per
# goto-carrying arm, guaranteeing :func:`_loop_return_legs` a bay of
# ``_BRANCH_SPACING + _GOTO_CORRIDOR`` = 8.  A fixed `_GOTO_CHANNEL` was
# tried and removed as an unmeasured guess.
_GOTO_CORRIDOR = 1 + 2 * _CLEARANCE


@dataclass
class _Plan:
    """One `render()` call's layout state, threaded through every helper.

    ``extents`` memoizes :func:`_subtree_extent` by node id.  Measuring is a
    dry-run `_layout`, exponential in nesting depth unmemoized (a depth-3
    program stalled past two minutes vs under a second).  The root keeps every
    keyed node alive, so no id is reused.
    """

    extents: dict[int, tuple[int, int, int, int]] = field(default_factory=dict)


def _has_goto(node: Node | None, seen: set[int] | None = None) -> bool:
    """Whether ``node``'s subtree contains a loop-back needing a bay corridor.

    Stops at a ``goto`` rather than following it.  A boolean: one corridor
    per goto-carrying arm, not per goto (:func:`_arm_spacing`).
    """
    if seen is None:
        seen = set()
    while node is not None and id(node) not in seen:
        seen.add(id(node))
        if node.goto is not None:
            return True
        if node.op == "?":
            return _has_goto(node.zero, seen) or _has_goto(node.nonzero, seen)
        node = node.next
    return False


def _subtree_extent(node: Node | None, plan: _Plan) -> tuple[int, int, int, int]:
    """Measure the bounding box ``node``'s subtree actually draws.

    ``(min_forward, max_forward, min_lateral, max_lateral)`` in grid units
    from the entry point, heading "forward".  Fork-count spacing was blind
    to ink: ``+[>+[>+[>+<-]<-]<-]>>>.`` and ``++[>++[>++[>+<-]<-]<-]>>>.``
    got identical 40/20/10 spacing, and a fork's arms were sized alike at 4
    ops vs 14.  Runs the real :func:`_layout` on a scratch cursor so it
    cannot drift, drawing every nested loop-back (their forks are inside the
    chain); only the chain's outermost ``goto`` is terminal.
    """
    if node is None:
        return (0, 0, 0, 0)
    cached = plan.extents.get(id(node))
    if cached is not None:
        return cached
    scratch = _Cursor(0, 0, _FORWARD)
    _layout(node, scratch, plan, measuring=True)
    points = [p for stroke in scratch.strokes for p in stroke] or [(0, 0)]
    ys = [p[0] for p in points]
    xs = [p[1] for p in points]
    extent = (min(ys), max(ys), min(xs), max(xs))
    plan.extents[id(node)] = extent
    return extent


def _arm_spacing(arm: Node | None, plan: _Plan) -> int:
    """How far a fork arm runs before laying out ``arm``'s own content.

    Far enough that the subtree's measured reach back toward the trunk
    clears it, plus :data:`_BRANCH_SPACING` as floor and margin.  No sibling
    term: ``reach_back`` already puts each box on its own side, and a lateral
    term amplified with depth (7760x3800 vs ~1600 at depth 3).  The arm's
    *lateral* reach is the fork's own trunk direction, reserved by
    :func:`_stem_len` instead, where it costs one stem rather than a
    depth-amplified box.  A goto-carrying arm adds one :data:`_GOTO_CORRIDOR`,
    guaranteeing :func:`_loop_return_legs` a bay of ``_BRANCH_SPACING +
    _GOTO_CORRIDOR`` = 8, the lane at :data:`_DIAGONAL_APPROACH` plus
    ``_CLEARANCE`` both sides.  One per arm, not per goto: nested returns ride
    their own fork's bay (dropping the multiplier shrank areas 17% at depth
    4 to 44% at depth 10).  A goto-free program renders pixel-identically.
    """
    if arm is None:
        return _BRANCH_SPACING
    # In the arm's frame, negative forward-extent is content behind the
    # entry point, toward the trunk.
    min_forward, _, _, _ = _subtree_extent(arm, plan)
    corridors = _GOTO_CORRIDOR if _has_goto(arm) else 0
    return _BRANCH_SPACING + max(-min_forward, 0) + corridors


# Ring offset outside the body's bounding box: the smallest satisfying
# `_CLEARANCE` against ink on the box edge.
_RING_OFFSET = _CLEARANCE + 1

# Where a loop-back lands on the stem, measured back from the fork vertex.
# Any interior offset works (the landing geometry is reserved); half the
# floor keeps the diagonal clear of both stem ends at every stem length.
_RETURN_STEM_T = _STEM_LEN // 2


def _returns_to(node: Node | None, target: Node, seen: set[int] | None = None) -> bool:
    """Whether a ``goto`` inside ``node``'s chain jumps back to ``target``.

    Mirrors :func:`_layout`'s walk: a ``?`` hands off to its two arms and a
    ``goto`` ends its chain, so neither's ``next`` is followed.
    """
    if seen is None:
        seen = set()
    while node is not None and id(node) not in seen:
        seen.add(id(node))
        if node.goto is not None:
            return node.goto is target
        if node.op == "?":
            return _returns_to(node.zero, target, seen) or _returns_to(
                node.nonzero, target, seen
            )
        node = node.next
    return False


def _stem_len(node: Node, plan: _Plan) -> int:
    """How far :func:`_layout` runs a ``?``'s stem before its branch point.

    A loop-back's ring reaches ``hi_x`` back along the trunk from the vertex
    (:func:`_loop_return_legs`), and that direction is *lateral* in the body
    arm's own frame, which :func:`_arm_spacing` does not reserve and nothing
    else does.  At :data:`_STEM_LEN` the ring wrapped back past the fork into
    the straight run drawn before it and the drift guard raised: every
    depth >= 2 program with a leading run of 6 or more `+` failed (5 cleared
    it).  Sizing the stem to the ring keeps the wrap inside the stem's span,
    which the fork's measured extent already covers.  Only a fork its own
    body loops back to pays it, so a goto-free program -- and any fork whose
    ring is shorter than the floor -- renders pixel-identically.
    """
    if not _returns_to(node.nonzero, node):
        return _STEM_LEN
    _, _, _, x1 = _subtree_extent(node.nonzero, plan)
    return max(_STEM_LEN, x1 + _RING_OFFSET + _CLEARANCE)


_Point = tuple[int, int]
_Box = tuple[int, int, int, int]  # (y0, y1, x0, x1)


def _perimeter_entry(ey: int, ex: int, box: _Box) -> _Point | None:
    """The canonical-frame point ``(ey, ex)`` if on ``box``'s perimeter, else None."""
    y0, y1, x0, x1 = box
    on_y = ey in (y0, y1) and x0 <= ex <= x1
    on_x = ex in (x0, x1) and y0 <= ey <= y1
    return (ey, ex) if on_y or on_x else None


def _ring_points(
    tip: _Point, box: _Box, bay_y: int, arrival_x: int
) -> list[_Point] | None:
    """Corner points from ``tip`` on ``box``'s perimeter around the ring to the bay.

    Enters the bay via the rear corner ``(bay_y, hi_x)`` so no bay segment
    crosses the arm stroke at ``x = 0``; ends at ``(bay_y, arrival_x)``.
    """
    ey, ex = tip
    y0, y1, x0, x1 = box
    far_y = y1 + _RING_OFFSET
    lo_x = x0 - _RING_OFFSET
    hi_x = x1 + _RING_OFFSET
    on_y = ey in (y0, y1) and x0 <= ex <= x1
    on_x = ex in (x0, x1) and y0 <= ey <= y1
    pts: list[_Point] = [tip]
    if on_x and ex == x1:  # rear side: out, then down to the bay corner
        pts += [(ey, hi_x), (bay_y, hi_x)]
    elif on_y and ey == y1:  # far side: out, over the far-rear corner, down
        pts += [(far_y, ex), (far_y, hi_x), (bay_y, hi_x)]
    elif on_x and ex == x0:  # vertex-ward side: the long way around
        pts += [(ey, lo_x), (far_y, lo_x), (far_y, hi_x), (bay_y, hi_x)]
    else:  # bay side
        if ex == 0:
            # Would land on the arm stroke's own line.
            return None
        if ex >= 1:
            pts += [(bay_y, ex)]
        else:
            # Left of the arm stroke: go around the ring.
            pts += [
                (bay_y, ex),
                (bay_y, lo_x),
                (far_y, lo_x),
                (far_y, hi_x),
                (bay_y, hi_x),
            ]
    pts.append((bay_y, arrival_x))
    return pts


def _axis_aligned_legs(pts: list[_Point]) -> list[tuple[_Point, int]] | None:
    """Unit-direction legs through ``pts``; None on a diagonal step."""
    legs: list[tuple[_Point, int]] = []
    for a, b in itertools.pairwise(pts):
        dy, dx = b[0] - a[0], b[1] - a[1]
        if dy and dx:  # pragma: no cover - geometry guard
            return None
        if not dy and not dx:
            continue
        direction = ((dy > 0) - (dy < 0), (dx > 0) - (dx < 0))
        legs.append((direction, abs(dy) + abs(dx)))
    return legs


def _loop_return_legs(
    start: tuple[int, int],
    target: Node,
    entries: dict[int, tuple[tuple[int, int], tuple[int, int]]],
    plan: _Plan,
) -> list[tuple[tuple[int, int], int]] | None:
    """Construct a loop-back's legs deterministically, without search.

    What makes nesting unbounded: search-based routing was a new congestion
    problem at every depth, and since the dry runs draw returns too, every
    parent's extent already contains its children's rings.  In the target
    fork's frame (``+y`` the body arm's heading): ``B0`` is the body's
    memoized extent; from the body's end on ``B0``'s perimeter step
    :data:`_RING_OFFSET` out, walk the ring to the corner nearest the stem
    (never crossing the arm stroke at ``x = 0``), ride the bay, and close
    with a :data:`_DIAGONAL_APPROACH` diagonal (a ``"merge"`` to the
    extractor, not a fork).

    The body's end must lie on its perimeter.
    """
    vertex, h = entries[id(target)]
    a_h = _turn_left(h)
    arm_run = _arm_spacing(target.nonzero, plan)
    entry_pt = (vertex[0] + a_h[0] * arm_run, vertex[1] + a_h[1] * arm_run)
    box = _subtree_extent(target.nonzero, plan)

    # `start` in the canonical frame (+y = a_h, +x = turn_left(a_h));
    # projection inverts `_rotate` exactly.
    ly, lx = _turn_left(a_h)

    def project(v: _Point) -> _Point:
        return v[0] * a_h[0] + v[1] * a_h[1], v[0] * ly + v[1] * lx

    ey, ex = project((start[0] - entry_pt[0], start[1] - entry_pt[1]))
    tip = _perimeter_entry(ey, ex, box)
    if tip is None:
        return None

    bay_y = box[0] - _RING_OFFSET
    # Guaranteed by `_arm_spacing`'s floor + corridor; a failure here is a
    # hand-built graph.
    if bay_y < -arm_run + _DIAGONAL_APPROACH:
        return None

    pts = _ring_points(tip, box, bay_y, _RETURN_STEM_T + _DIAGONAL_APPROACH)
    if pts is None:
        return None
    pts.append((-arm_run + _DIAGONAL_APPROACH, _RETURN_STEM_T + _DIAGONAL_APPROACH))
    body = _axis_aligned_legs(pts)
    assert body is not None  # _ring_points steps are axis-aligned
    body.append(((-1, -1), _DIAGONAL_APPROACH))
    return [(_rotate(d, a_h), n) for d, n in body]


def _layout(
    node: Node | None,
    cursor: _Cursor,
    plan: _Plan,
    entries: dict[int, tuple[tuple[int, int], tuple[int, int]]] | None = None,
    *,
    measuring: bool = False,
) -> None:
    """Lay out ``node``'s chain from ``cursor``'s current point.

    ``entries`` maps a ``?``'s ``id`` to its ``(vertex, heading)``; a
    ``goto`` reconnects on the stem :data:`_RETURN_STEM_T` behind the vertex.
    ``measuring`` runs the layout for
    :func:`_subtree_extent`: nested ``goto`` returns are drawn in both modes,
    and only a ``goto`` whose fork is outside the chain is terminal.
    """
    if entries is None:
        entries = {}
    while node is not None:
        if node.op == "?":
            cursor.advance(cursor.heading, _stem_len(node, plan))
            entries[id(node)] = ((cursor.y, cursor.x), cursor.heading)
            right, left = cursor.branch()
            right.advance(right.heading, _arm_spacing(node.zero, plan))
            right.finish()
            left.advance(left.heading, _arm_spacing(node.nonzero, plan))
            left.finish()
            _layout(node.zero, right, plan, entries, measuring=measuring)
            _layout(node.nonzero, left, plan, entries, measuring=measuring)
            right.finish()
            left.finish()
            cursor.strokes.extend(right.strokes)
            cursor.strokes.extend(left.strokes)
            return
        op, count = node.op, 1
        if op in "+-":  # only these repeats merge into one kink (see `_OPS`)
            while (
                node.next is not None and node.next.op == op and node.next.goto is None
            ):
                node = node.next
                count += 1
        cursor.emit_op(op, count)
        if node.goto is not None:
            _draw_loop_back(cursor, node.goto, entries, plan, measuring=measuring)
            return
        node = node.next
    cursor.finish()


class Picture(Canvas):
    """A canvas that is enlarged and saved."""

    def upscale(self, factor: int) -> Picture:
        """Replicate every pixel into a ``factor`` x ``factor`` block.

        Exactly what :func:`extract.normalize_scale` undoes; redrawing at a
        larger unit would move vertices onto a different lattice.
        """
        if factor < 1:
            raise ValueError(f"scale factor must be at least 1, got {factor}")
        if factor == 1:
            return self
        out = Picture(self.width * factor, self.height * factor)
        for y, row in enumerate(self.pixels):
            wide = bytearray(len(row) * factor)
            for k in range(factor):
                wide[k::factor] = row
            for k in range(factor):
                out.pixels[y * factor + k] = bytearray(wide)
        return out

    def save(self, path: str) -> None:
        """Write the canvas to ``path`` as an 8-bit greyscale PNG."""
        png.write_grey_file(path, self.pixels)


def _rasterize(
    strokes: list[list[tuple[int, int]]], start_heading: tuple[int, int], unit: int
) -> Picture:
    """Draw ``strokes`` (cell coordinates) and the start arrowhead on a canvas."""
    ys = [p[0] for stroke in strokes for p in stroke]
    xs = [p[1] for stroke in strokes for p in stroke]
    if not ys:
        raise ValueError("program produced an empty path")
    min_y, max_y = min(ys), max(ys)
    min_x, max_x = min(xs), max(xs)

    margin = unit
    width = (max_x - min_x) * unit + margin * 2
    height = (max_y - min_y) * unit + margin * 2

    def to_px(pt: tuple[int, int]) -> tuple[float, float]:
        y, x = pt
        return (x - min_x) * unit + margin, (y - min_y) * unit + margin

    canvas = Picture(width, height)
    for stroke in strokes:
        canvas.line([to_px(p) for p in stroke])

    start_px, start_py = to_px((0, 0))
    _arrowhead(canvas, start_py, start_px, start_heading, unit)
    return canvas


def render(
    root: Node,
    start_heading: tuple[int, int] = (-1, 0),
    scale: int = 1,
    *,
    unit: int = _UNIT,
) -> Picture:
    """Lay out and rasterize a Line program, returning a :class:`Picture`.

    ``start_heading`` defaults to "up", as every wiki example.
    """
    _check_unit(unit)
    plan = _Plan()
    occupied: set[tuple[int, int]] = set()
    cursor = _Cursor(0, 0, start_heading, occupied=occupied)
    entries: dict[int, tuple[tuple[int, int], tuple[int, int]]] = {}
    _layout(root, cursor, plan, entries)

    canvas = _rasterize(cursor.strokes, start_heading, unit)
    # scale replicates pixels (extract.normalize_scale divides it out); 1 matches
    # the wiki.  Against JPEG a 1px drawing extracts exactly down to quality 34
    # and is destroyed by 28, 2x holds to 15, 4x to 10: redundancy at write time,
    # not leniency at read time (extract.coverage_gap stays strict).
    return canvas.upscale(scale)
