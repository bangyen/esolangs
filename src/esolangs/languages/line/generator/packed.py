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
from .render import Canvas, _arrowhead, _tip
from .shared import CanvasPlan
from .small_tree import _MARGIN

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


def _rot_box(box: Box, heading: Point) -> Box:
    """Rotate axis-aligned ``box`` from the down-heading frame onto ``heading``."""
    top, bot, left, right = box
    hy, hx = heading
    if hy == 1:
        return box
    if hy == -1:
        return (-bot, -top, -right, -left)
    if hx == 1:
        return (-right, -left, top, bot)
    return (left, right, -bot, -top)


def _union2(a: Box, b: Box) -> Box:
    return (
        min(a[0], b[0]),
        max(a[1], b[1]),
        min(a[2], b[2]),
        max(a[3], b[3]),
    )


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
#: Layouts by node, whether it is the root, and whether lead-ins are short.
_Seen = dict[tuple[int, bool, bool], tuple[_Lay, ...]]
_Pair = tuple[int, Box, Box, int, _Option, _Option]  # flatness, box, core, drop


def _stem(ops: list[str], unit: int, *, short: bool, root: bool) -> list[Point]:
    """The stem's points; ``short`` gives reads a one-unit lead-in.

    The two-unit lead-in keeps a kink off the start arrow, so the root's first
    read keeps it either way.
    """
    points = [(0, 0)]
    y = x = 0
    for index, op in enumerate(ops):
        segments = _op_segments(op, 1, short_runs=True)
        if short and op == "i" and not (root and index == 0):
            segments = [(segments[0][0], 1), *segments[1:]]
        for (dy, dx), run in segments:
            y += dy * run * unit
            x += dx * run * unit
            points.append((y, x))
    return points


def _layout(
    node: Node, unit: int, seen: _Seen, *, root: bool = False, short: bool = False
) -> tuple[_Lay, ...]:
    """Candidate layouts of ``node``, flattest first; ``seen`` holds those drawn."""
    key = id(node), root, short
    if key not in seen:
        seen[key] = _laid(node, unit, seen, root=root, short=short)
    return seen[key]


def _laid(
    node: Node, unit: int, seen: _Seen, *, root: bool, short: bool
) -> tuple[_Lay, ...]:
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
    stem = _stem(ops, unit, short=short, root=root)
    lead = stem[1][0] if stem[1][1] == 0 else 0
    sbox = _bbox(stem)
    core = _bbox(stem[1:] if lead else stem)
    found: tuple[_Lay, ...]
    if fork is None:
        found = (_Lay((tuple(stem),), (), sbox, core, (0, lead, 0, 0)),)
    else:
        found = _fork(
            stem, sbox, core, (0, lead, 0, 0), fork, unit, seen, root=root, short=short
        )
    return found


def _options(
    children: tuple[_Lay, ...], side: Point, fork_at: Point, sbox: Box, unit: int
) -> list[_Placed]:
    """Clear placements on the ``side`` arm, with their placed boxes."""
    fy, fx = fork_at
    s = side[1]
    st, sb, sl, sr = sbox
    found: list[_Placed] = []
    for child in children:
        for heading in (side, _DOWN, _UP):
            ct, cb, cl, cr = _rot_box(child.core, heading)
            lt, lb, ll, lr = _rot_box(child.lead, heading)
            arm = unit
            if heading == _DOWN:
                # Both children may hang below the arms: each clears the axis.
                arm = max(arm, (-cl if s > 0 else cr) + _GAP // 2 + 1)
            # Shortest arm clearing the stem sideways.
            if cb + _GAP >= st - fy and sb + _GAP >= ct + fy:
                reach = sr - fx - cl if s > 0 else fx + cr - sl
                if reach + _GAP + 1 > arm:
                    arm = reach + _GAP + 1
            if heading != side and lb + _GAP >= st - fy and sb + _GAP >= lt + fy:
                reach = sr - fx - ll if s > 0 else fx + lr - sl
                if reach + _GAP + 1 > arm:
                    arm = reach + _GAP + 1
            fct, fcb = ct + fy, cb + fy
            flt, flb = lt + fy, lb + fy
            ex = fx + s * arm
            fcl, fcr = cl + ex, cr + ex
            al, ar = (fx, ex) if s > 0 else (ex, fx)
            # The reaches clear the stem and lead; every core sits at least
            # _GAP + 1 past its entry row (a leaf's by a unit >= 8, a fork's by
            # its drop), so it clears the arm in every heading.
            assert fcb + 2 < st or sb + 2 < fct or fcr + 2 < sl or sr + 2 < fcl
            assert fcb + 2 < fy or fy + 2 < fct or fcr + 2 < al or ar + 2 < fcl
            assert (
                heading == side
                or flb + 2 < st
                or sb + 2 < flt
                or lr + ex + 2 < sl
                or sr + 2 < ll + ex
            )
            bt, bb, bl, br = _rot_box(child.box, heading)
            found.append(
                (
                    (child, heading, (fy, ex)),
                    (bt + fy, bb + fy, bl + ex, br + ex),
                    (fct, fcb, fcl, fcr),
                    (flt, flb, ll + ex, lr + ex),
                    (fy, fy, al, ar),
                )
            )
    return found


def _pair_candidates(
    zero: list[_Placed],
    nonzero: list[_Placed],
    sbox: Box,
    stem_core: Box,
    arrow: int | None = None,
) -> list[_Pair]:
    """Placed pairs; ``arrow`` is the root's arrowhead reach, there being no arm."""
    found: list[_Pair] = []
    for a, a_box, a_core, a_lead, a_arm in zero:
        act, acb, acl, acr = a_core
        alt, alb, all_, alr = a_lead
        aat, aab, aal, aar = a_arm
        abt, abb, abl, abr = a_box
        for b, b_box, b_core, b_lead, b_arm in nonzero:
            # _options keeps each side's core, lead and arm strictly on its
            # own side of the fork column (a hanging core by its arm floor),
            # and the two arms leave on opposite sides: every pair is clear.
            bct, bcb, bcl, bcr = b_core
            assert acb + 2 < bct or bcb + 2 < act or acr + 2 < bcl or bcr + 2 < acl
            bat, bab, bal, bar = b_arm
            assert acb + 2 < bat or bab + 2 < act or acr + 2 < bal or bar + 2 < acl
            assert bcb + 2 < aat or aab + 2 < bct or bcr + 2 < aal or aar + 2 < bcl
            assert alb + 2 < bct or bcb + 2 < alt or alr + 2 < bcl or bcr + 2 < all_
            blt, blb, bll, blr = b_lead
            assert blb + 2 < act or acb + 2 < blt or blr + 2 < acl or acr + 2 < bll
            assert alb + 2 < blt or blb + 2 < alt or alr + 2 < bll or blr + 2 < all_
            assert alb + 2 < bat or bab + 2 < alt or alr + 2 < bal or bar + 2 < all_
            assert blb + 2 < aat or aab + 2 < blt or blr + 2 < aal or aar + 2 < bll
            # All but the entry lead stays _GAP + 1 below the entry row, so a
            # parent's arm may run along that row; lengthen the stem to keep it.
            bbt, bbb, bbl, bbr = b_box
            top_ab = min(abt, bbt)
            drop = 3 - top_ab if top_ab < 3 else 0
            if arrow is not None:
                # No parent arm runs along the root's entry row: only parts
                # under the arrowhead keep clear of it (AND 197 -> 187 rows).
                clear = arrow + _GAP + 1
                under = [
                    clear + 1 - top
                    for top, _, left, right in (a_box, b_box, a_arm, b_arm)
                    if left <= clear and right >= -clear
                ]
                drop = min(drop, max([0, *under]))
            low = (
                min(top_ab, aat, bat) + drop,
                max(abb, bbb, aab, bab) + drop,
                min(abl, bbl, aal, bal),
                max(abr, bbr, aar, bar),
            )
            box = _union2(sbox, low)
            flat = box[1] - box[0] + box[3] - box[2]
            found.append((flat, box, _union2(stem_core, low), drop, a, b))
    return found


def _fork(
    stem: list[Point],
    sbox: Box,
    stem_core: Box,
    stem_lead: Box,
    fork: Node,
    unit: int,
    seen: _Seen,
    *,
    root: bool = False,
    short: bool = False,
) -> tuple[_Lay, ...]:
    assert fork.zero is not None
    assert fork.nonzero is not None
    fork_at = stem[-1]
    zero = _options(
        _layout(fork.zero, unit, seen, short=short),
        _turn_right(_DOWN),
        fork_at,
        sbox,
        unit,
    )
    nonzero = _options(
        _layout(fork.nonzero, unit, seen, short=short),
        _turn_left(_DOWN),
        fork_at,
        sbox,
        unit,
    )
    found = _pair_candidates(
        zero, nonzero, sbox, stem_core, _tip(unit) if root else None
    )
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


def packed_plan(root: Node, unit: int, *, square: bool = False) -> CanvasPlan:
    """Plan ``root`` packed by area, or ``square`` by its longer side first.

    Raises ValueError for trees it cannot draw.
    """
    tip = _tip(unit)

    def frame(lay: _Lay) -> Box:
        """The box with the arrowhead at the entry, inside the margin."""
        top, bottom, left, right = _union2(lay.box, (-tip, tip, -tip, tip))
        return top - _MARGIN, bottom + _MARGIN, left - _MARGIN, right + _MARGIN

    def score(lay: _Lay) -> tuple[int, int]:
        top, bottom, left, right = frame(lay)
        sides = bottom - top + 1, right - left + 1
        return max(sides) if square else 0, sides[0] * sides[1]

    # Both lead-ins race: the short one packs larger on some tables (34 of
    # the 256 n=3 tables by area, 42 of 80 balanced n=4..5 by side).
    seen: _Seen = {}
    lays = [
        lay
        for short in (False, True)
        for lay in _layout(root, unit, seen, root=True, short=short)
    ]
    lay = min(lays, key=score)
    top, bottom, left, right = frame(lay)
    width, height = right - left + 1, bottom - top + 1

    def rasterize() -> Canvas:
        strokes: list[list[Point]] = []
        lay.flatten(_DOWN, (-top, -left), strokes)
        canvas = Canvas(width, height)
        for stroke in strokes:
            canvas.line([(x, y) for y, x in stroke])
        _arrowhead(canvas, -top, -left, _DOWN, unit)
        return canvas

    return CanvasPlan(rasterize, width, height)
