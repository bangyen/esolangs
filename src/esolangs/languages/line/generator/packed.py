"""Packed layout for acyclic Line trees, in pixels rather than grid cells.

Each subtree is laid out in its own frame: entry at (0, 0), heading down.  At
a fork each child goes straight out of its arm, turns down below it, or turns
up beside the stem; children are rotated, never mirrored, so the zero/nonzero
sides survive.  Each subtree offers its parent its ``_KEEP`` flattest
uncontained layouts and the root keeps the smallest area: n=8 random 1847 is
4,246,326 pixels with one, 4,143,714 with two to six.  Picking by area at
every fork makes wide, flat composites (1.03x against 2.22x smaller at n=8).

Parts keep ``_GAP`` blank pixels apart on their bounding boxes.  Measured on
the extractor (notes/line-packing-20261211): one blank pixel reads beside a
straight run, a fork stem, a corner or a head-on end, but a fork arm and a
bend facing a line need two; no gap from 1 to 6 misread, the failures refuse.
"""

from __future__ import annotations

from dataclasses import dataclass

from .layout import Node, _op_segments, _turn_left, _turn_right
from .render import Canvas, _arrowhead
from .shared import CanvasPlan

_GAP = 2
_KEEP = 2
_DOWN = (1, 0)
_UP = (-1, 0)

Point = tuple[int, int]
Box = tuple[int, int, int, int]  # top, bottom, left, right


def _rot(p: Point, heading: Point) -> Point:
    """Rotate ``p`` from the down-heading frame onto ``heading``, unmirrored."""
    y, x = p
    hy, hx = heading
    ly, lx = _turn_left(heading)
    # (forward, left) coordinates of p in the down frame, whose left is (0, 1)
    return (y * hy + x * ly, y * hx + x * lx)


def _add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def _bbox(points: list[Point]) -> Box:
    ys = [p[0] for p in points]
    xs = [p[1] for p in points]
    return (min(ys), max(ys), min(xs), max(xs))


def _place(box: Box, heading: Point, at: Point) -> Box:
    return _bbox([_add(at, _rot((y, x), heading)) for y in box[:2] for x in box[2:]])


def _union(*boxes: Box) -> Box:
    return (
        min(b[0] for b in boxes),
        max(b[1] for b in boxes),
        min(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def _apart(a: Box, b: Box) -> bool:
    """Boxes separated by at least ``_GAP`` blank pixels."""
    g = _GAP
    return a[1] + g < b[0] or b[1] + g < a[0] or a[3] + g < b[2] or b[3] + g < a[2]


def _inside(a: Box, b: Box) -> bool:
    return b[0] <= a[0] and a[1] <= b[1] and b[2] <= a[2] and a[3] <= b[3]


@dataclass(frozen=True, slots=True)
class _Lay:
    """A subtree in its own frame; children are placed, not copied."""

    strokes: tuple[tuple[Point, ...], ...]
    children: tuple[tuple[_Lay, Point, Point], ...]  # (layout, heading, entry)
    box: Box
    core: Box  # box without the straight entry lead
    lead: Box

    def flatten(self, heading: Point, at: Point, out: list[list[Point]]) -> None:
        out.extend([_add(at, _rot(p, heading)) for p in s] for s in self.strokes)
        for child, h, entry in self.children:
            child.flatten(_rot(h, heading), _add(at, _rot(entry, heading)), out)


_Option = tuple[_Lay, Point, Point]  # layout, heading, entry
_Placed = tuple[_Option, Box, Box, Box, Box]  # option, box, core, lead, arm
_Pair = tuple[int, Box, Box, int, _Option, _Option]  # flatness, box, core, drop


def _stem(ops: list[str], unit: int) -> list[Point]:
    points = [(0, 0)]
    y = x = 0
    for op in ops:
        for (dy, dx), run in _op_segments(op, 1, short_runs=True):
            y += dy * run * unit
            x += dx * run * unit
            points.append((y, x))
    return points


def _layout(
    node: Node, unit: int, memo: dict[int, tuple[_Lay, ...]]
) -> tuple[_Lay, ...]:
    """Candidate layouts of ``node``, flattest first."""
    if id(node) in memo:
        return memo[id(node)]
    ops: list[str] = []
    fork: Node | None = node
    while fork is not None and fork.op != "?":
        if fork.goto is not None:
            raise ValueError("packed layout draws acyclic trees only")
        ops.append(fork.op)
        fork = fork.next
    if not ops:
        # A fork at the entry would put its arms on the parent's arm row.
        raise ValueError("packed layout needs an opcode before every fork")
    stem = _stem(ops, unit)
    lead = stem[1][0] if stem[1][1] == 0 else 0
    sbox = _bbox(stem)
    core = _bbox(stem[1:] if lead else stem)
    found: tuple[_Lay, ...]
    if fork is None:
        found = (_Lay((tuple(stem),), (), sbox, core, (0, lead, 0, 0)),)
    else:
        found = _fork(stem, sbox, core, (0, lead, 0, 0), fork, unit, memo)
    memo[id(node)] = found
    return found


def _options(
    children: tuple[_Lay, ...], side: Point, fork_at: Point, sbox: Box, unit: int
) -> list[_Placed]:
    """Clear placements on the ``side`` arm, with their placed boxes."""
    fy, fx = fork_at
    s = side[1]
    found = []
    for child in children:
        for heading in (side, _DOWN, _UP):
            core = _place(child.core, heading, (0, 0))
            lead = _place(child.lead, heading, (0, 0))
            arm = unit
            if heading == _DOWN:
                # Both children may hang below the arms: each clears the axis.
                arm = max(arm, (-core[2] if s > 0 else core[3]) + _GAP // 2 + 1)
            # Shortest arm clearing the stem sideways; the loop below confirms.
            for box in (core, lead) if heading != side else (core,):
                if box[1] + _GAP >= sbox[0] - fy and sbox[1] + _GAP >= box[0] + fy:
                    reach = sbox[3] - fx - box[2] if s > 0 else fx + box[3] - sbox[2]
                    arm = max(arm, reach + _GAP + 1)
            while True:
                entry = (fy, fx + s * arm)
                core = _place(child.core, heading, entry)
                lead = _place(child.lead, heading, entry)
                arm_box = _bbox([fork_at, entry])
                clear = _apart(core, sbox) and _apart(core, arm_box)
                if heading != side:
                    clear = clear and _apart(lead, sbox)
                if clear:
                    break
                arm += 1
            box = _place(child.box, heading, entry)
            found.append(((child, heading, entry), box, core, lead, arm_box))
    return found


def _fork(
    stem: list[Point],
    sbox: Box,
    stem_core: Box,
    stem_lead: Box,
    fork: Node,
    unit: int,
    memo: dict[int, tuple[_Lay, ...]],
) -> tuple[_Lay, ...]:
    assert fork.zero is not None
    assert fork.nonzero is not None
    fork_at = stem[-1]
    zero = _options(
        _layout(fork.zero, unit, memo), _turn_right(_DOWN), fork_at, sbox, unit
    )
    nonzero = _options(
        _layout(fork.nonzero, unit, memo), _turn_left(_DOWN), fork_at, sbox, unit
    )
    found: list[_Pair] = []
    for a, a_box, a_core, a_lead, a_arm in zero:
        for b, b_box, b_core, b_lead, b_arm in nonzero:
            if not (
                _apart(a_core, b_core)
                and _apart(a_core, b_arm)
                and _apart(b_core, a_arm)
                and _apart(a_lead, b_core)
                and _apart(b_lead, a_core)
                and _apart(a_lead, b_lead)
                and _apart(a_lead, b_arm)
                and _apart(b_lead, a_arm)
            ):
                continue
            # All but the entry lead stays _GAP + 1 below the entry row, so a
            # parent's arm may run along that row; lengthen the stem to keep it.
            drop = max(0, _GAP + 1 - min(a_box[0], b_box[0]))
            low = _union(a_box, b_box, a_arm, b_arm)
            low = (low[0] + drop, low[1] + drop, low[2], low[3])
            box = _union(sbox, low)
            flat = box[1] - box[0] + box[3] - box[2]
            found.append((flat, box, _union(stem_core, low), drop, a, b))
    if not found:
        raise ValueError("no clear packed placement")
    found.sort(key=lambda pair: pair[0])
    kept: list[_Pair] = []
    for pair in found:
        if not any(_inside(k[1], pair[1]) and _inside(k[2], pair[2]) for k in kept):
            kept.append(pair)
            if len(kept) == _KEEP:
                break
    fy, fx = fork_at
    lays = []
    for _, box, core, drop, a, b in kept:
        joint = (fy + drop, fx)
        strokes = [tuple([*stem, joint] if drop else stem)]
        children = []
        for child, heading, (ey, ex) in (a, b):
            strokes.append((joint, (ey + drop, ex)))
            children.append((child, heading, (ey + drop, ex)))
        lays.append(_Lay(tuple(strokes), tuple(children), box, core, stem_lead))
    return tuple(lays)


def packed_plan(root: Node, unit: int) -> CanvasPlan:
    """Plan ``root`` packed; raises ValueError for trees it cannot draw."""

    def area(lay: _Lay) -> int:
        top, bottom, left, right = lay.box
        return (bottom - top + 2 * unit) * (right - left + 2 * unit)

    lay = min(_layout(root, unit, {}), key=area)
    top, bottom, left, right = lay.box
    width, height = right - left + 2 * unit, bottom - top + 2 * unit

    def rasterize() -> Canvas:
        strokes: list[list[Point]] = []
        lay.flatten(_DOWN, (unit - top, unit - left), strokes)
        canvas = Canvas(width, height)
        for stroke in strokes:
            canvas.line([(x, y) for y, x in stroke])
        _arrowhead(canvas, unit - top, unit - left, _DOWN, unit)
        return canvas

    return CanvasPlan(rasterize, width, height)
