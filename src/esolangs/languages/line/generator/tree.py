"""The drawn decision tree: a ``?`` an input that matters, a leaf an answer.

Every test reads its input into one cell, which the fork has consumed by the
next.  An ignored input is read there before the one that overwrites it, those
after the last kept one through a spare cell.

Each subtree is laid out once in its own frame, entry at (0, 0) and heading
down.  At a fork a child goes straight out of its arm, turns down below it or
turns up beside the stem, whichever pair is flattest; children are rotated,
never mirrored, so the zero and nonzero sides survive.  Parts keep ``_GAP``
blank pixels apart on their boxes.  Measured on the extractor
(notes/line-packing-20261211): one blank pixel reads beside a straight run, a
fork stem, a corner or a head-on end, but a fork arm and a bend facing a line
need two.
"""

from __future__ import annotations

from collections.abc import Iterator
from functools import cache, reduce
from itertools import product
from typing import NamedTuple

from esolangs.generation.projection import InputProjection

from .layout import Node, _op_segments, _rotate, chain, follow
from .render import CanvasPlan, _tip, stroke_plan

type Point = tuple[int, int]
type Box = tuple[int, int, int, int]  # top, bottom, left, right

_GAP = 2
_DOWN, _UP = (1, 0), (-1, 0)
#: The arms' headings, for zero and for nonzero.
_SIDES = (0, -1), (0, 1)


def tree_graph(projection: InputProjection) -> Node:
    """Return the decision tree's nodes, equal subtrees one object.

    A last test whose answer is the bit itself is not drawn: the cell already
    holds it.
    """
    n, kept, table = projection
    if not kept:
        return chain(*"i" * n, ">", *"+" * int(table[0]), "o")
    after = n - 1 - kept[-1]

    @cache
    def fork(depth: int, entries: str, known: int) -> Node:
        if depth == len(kept):
            value = int(entries)
            return chain(*"+" * (value - known), *"-" * (known - value), "o")
        reads = "i" * (kept[depth] - (kept[depth - 1] if depth else -1))
        if len(entries) == 2 and after:
            reads += ">" + "i" * after + "<"
        if entries == "01":
            return chain(*reads, "o")
        half = len(entries) // 2
        zero = fork(depth + 1, entries[:half], 0)
        return follow(reads, Node("?", None, zero, fork(depth + 1, entries[half:], 1)))

    return fork(0, table, 0)


class _Lay(NamedTuple):
    """A subtree in its own frame; children are placed, not copied."""

    stroke: list[Point]
    children: list[_Placed]
    box: Box
    #: The box without the straight lead-in, and the end of that.
    core: Box
    lead: int


class _Placed(NamedTuple):
    """A child, turned to ``heading``, with its entry at ``at``."""

    lay: _Lay
    heading: Point
    at: Point
    #: What it and its arm cover.
    parts: tuple[Box, Box]


def _bounds(points: list[Point]) -> Box:
    rows, columns = zip(*points, strict=True)
    return min(rows), max(rows), min(columns), max(columns)


def _union(a: Box, b: Box) -> Box:
    return min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3])


def _turned(box: Box, heading: Point, at: Point = (0, 0)) -> Box:
    """Rotate ``box`` from heading down onto ``heading``, and move it to ``at``."""
    corners = [_rotate(corner, heading) for corner in product(box[:2], box[2:])]
    return _bounds([(y + at[0], x + at[1]) for y, x in corners])


def _placed(
    child: _Lay, side: Point, fork: Point, stem: Box, unit: int
) -> Iterator[_Placed]:
    """Yield ``child`` at the end of the shortest clear arm, each way round."""
    y, x = fork
    top, bottom, left, right = stem
    out = side[1]
    edge = right - x if out > 0 else x - left
    lead = 0, child.lead, 0, 0
    for heading in (side, _DOWN, _UP):
        near = _turned(child.core, heading)
        arm = unit
        if heading == _DOWN:
            # Both children may hang below the arms: each clears the axis.
            arm = max(arm, (-near[2] if out > 0 else near[3]) + _GAP // 2 + 1)
        # Clear the stem sideways; the lead of a child going straight is on its arm.
        for part in [near, _turned(lead, heading)][: 1 + (heading != side)]:
            if part[1] + _GAP >= top - y and bottom + _GAP >= part[0] + y:
                reach = edge + (-part[2] if out > 0 else part[3])
                arm = max(arm, reach + _GAP + 1)
        at = y, x + out * arm
        yield _Placed(
            child, heading, at, (_turned(child.box, heading, at), _bounds([fork, at]))
        )


def _drop(parts: list[Box], tip: int | None) -> int:
    """How much longer the stem is for all but its lead to clear the entry's row.

    A parent's arm may run along that row.  The root has none, only the arrowhead
    that reaches ``tip``, so there it is what lies under the arrowhead that counts.
    """
    drop = max(0, 3 - min(part[0] for part in parts))
    if tip is None:
        return drop
    clear = tip + _GAP + 1
    under = [
        clear + 1 - top
        for top, _, left, right in parts
        if left <= clear and right >= -clear
    ]
    return min(drop, max([0, *under]))


def _laid(root: Node, unit: int) -> _Lay:
    """Lay ``root`` out, each subtree once."""
    seen: dict[int, _Lay] = {}

    def lay(node: Node, tip: int | None = None) -> _Lay:
        if tip is None and id(node) in seen:
            return seen[id(node)]
        entry, y, x = node, 0, 0
        stroke = [(0, 0)]
        while node.op != "?":
            segments = _op_segments(node.op, 1, short_runs=True)
            if node.op == "i" and (tip is None or len(stroke) > 1):
                # Only the first read needs two units, off the start arrow.
                segments[0] = segments[0][0], 1
            for (dy, dx), run in segments:
                y, x = y + dy * run * unit, x + dx * run * unit
                stroke.append((y, x))
            if node.next is None:
                break
            node = node.next
        box, core, lead = _bounds(stroke), _bounds(stroke[1:]), stroke[1][0]
        children: list[_Placed] = []
        if node.op == "?":
            assert node.zero is not None
            assert node.nonzero is not None
            zero, nonzero = (
                list(_placed(lay(child), side, (y, x), box, unit))
                for child, side in zip((node.zero, node.nonzero), _SIDES, strict=True)
            )

            def size(pair: tuple[_Placed, _Placed]) -> int:
                """Half the perimeter with ``pair`` on the stem."""
                parts = [part for child in pair for part in child.parts]
                drop = _drop(parts, tip)
                under = [(a + drop, b + drop, c, d) for a, b, c, d in parts]
                top, bottom, left, right = reduce(_union, under, box)
                return bottom - top + right - left

            pair = min(product(zero, nonzero), key=size)
            parts = [part for child in pair for part in child.parts]
            drop = _drop(parts, tip)
            under = [(a + drop, b + drop, c, d) for a, b, c, d in parts]
            box, core = reduce(_union, under, box), reduce(_union, under, core)
            children = [
                child._replace(at=(child.at[0] + drop, child.at[1])) for child in pair
            ]
            stroke += [(y + drop, x)] * bool(drop)
        laid = _Lay(stroke, children, box, core, lead)
        if tip is None:
            seen[id(entry)] = laid
        return laid

    return lay(root, _tip(unit))


def _strokes(lay: _Lay, heading: Point, at: Point) -> Iterator[list[Point]]:
    """Yield the strokes of ``lay`` turned to ``heading`` with its entry at ``at``."""

    def moved(point: Point) -> Point:
        y, x = _rotate(point, heading)
        return y + at[0], x + at[1]

    yield [*map(moved, lay.stroke)]
    for child in lay.children:
        end = moved(child.at)
        yield [moved(lay.stroke[-1]), end]
        yield from _strokes(child.lay, _rotate(child.heading, heading), end)


def tree_plan(root: Node, unit: int) -> CanvasPlan:
    """Plan the drawing of an acyclic ``root``."""
    lay = _laid(root, unit)
    return stroke_plan(lay.box, lambda: _strokes(lay, _DOWN, (0, 0)), unit)
