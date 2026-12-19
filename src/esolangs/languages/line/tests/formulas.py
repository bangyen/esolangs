"""Independent projected-inline geometry and mixed command bounds."""

from itertools import product

from esolangs.generation.requests import TruthTable, project_inputs
from esolangs.languages.line.generator import (
    _BOOLEAN_UNIT,
    _inline_boolean,
    _tree_plan,
)
from esolangs.languages.line.generator.layout import (
    _FORWARD,
    _TREE_GAP,
    _op_segments,
    _rotate,
    _turn_left,
    _turn_right,
)
from esolangs.languages.line.generator.render import _UNIT

type Box = tuple[int, int, int, int]  # (top, bottom, left, right), in units


def _corners(box: Box) -> list[tuple[int, int]]:
    return [(y, x) for y in box[:2] for x in box[2:]]


def _span(points: list[tuple[int, int]]) -> Box:
    ys, xs = zip(*points, strict=True)
    return min(ys), max(ys), min(xs), max(xs)


def _chain(ops: str, tail: Box, *, heading: tuple[int, int] = _FORWARD) -> Box:
    """Box of ``ops`` drawn one after another, then ``tail`` from where they end."""
    tail = _span([_rotate(corner, heading) for corner in _corners(tail)])
    for op in reversed(ops):
        points = [(0, 0)]
        y = x = 0
        for (dy, dx), steps in _op_segments(op, 1, short_runs=True):
            y, x = y + dy * steps, x + dx * steps
            points.append((y, x))
        points += [(y + cy, x + cx) for cy, cx in _corners(tail)]
        tail = _span(points)
    return tail


def _fork(zero: Box, nonzero: Box) -> Box:
    """Box of a ``?`` whose arms turn right (zero) and left (nonzero)."""
    points = [(0, 0), (_TREE_GAP, 0)]
    for box, heading in (
        (zero, _turn_right(_FORWARD)),
        (nonzero, _turn_left(_FORWARD)),
    ):
        margin = 1 if box[0] == 0 else _TREE_GAP
        spacing = margin + max(-box[0], 0)
        for corner in _corners(box):
            dy, dx = _rotate(corner, heading)
            points.append(
                (_TREE_GAP + heading[0] * spacing + dy, heading[1] * spacing + dx)
            )
    return _span(points)


def _maximal(boxes: set[Box]) -> set[Box]:
    """Drop every box another contains: _fork and _chain only grow with their arms."""
    return {
        a
        for a in boxes
        if not any(
            b != a and b[0] <= a[0] and b[1] >= a[1] and b[2] <= a[2] and b[3] >= a[3]
            for b in boxes
        )
    }


def inline_boxes(n: int, kept: tuple[int, ...]) -> list[Box]:
    """Bound all leaf choices with one consistent physical read schedule."""
    empty: Box = (0, 0, 0, 0)
    if not kept:
        return [_chain("i" * n + ">" + "+" * bit + "o", empty) for bit in (0, 1)]
    trailing = n - kept[-1] - 1

    def leaf_box(ops: str, heading: tuple[int, int]) -> Box:
        if not trailing:
            return _chain(ops, empty)
        return _chain(">", _chain("i" * trailing + "<" + ops, empty), heading=heading)

    zero = {leaf_box(leaf, _turn_right(_FORWARD)) for leaf in ("o", "+o")}
    one = {leaf_box(leaf, _turn_left(_FORWARD)) for leaf in ("o", "-o")}
    level = _maximal({_fork(a, b) for a, b in product(zero, one)})
    for depth in reversed(range(len(kept) - 1)):
        stem = "i" * (kept[depth + 1] - kept[depth])
        arms = _maximal({_chain(stem, box) for box in level})
        level = _maximal({_fork(a, b) for a, b in product(arms, repeat=2)})
    return [_chain("i" * (kept[0] + 1), box) for box in level]


_SMALL_AREAS = (2_683_200, 5_435_200, 10_996_800, 22_132_800)


def _pixels(n: int, _: str) -> int:
    """Return the short inline ceiling, proved in docs/proofs/line-sharing.md."""
    if n < 10:
        return _SMALL_AREAS[n - 6]
    return _UNIT**2 * ((352 << ((n - 10) // 2)) - 2) * ((320 << ((n - 9) // 2)) - 2)


def route_sizes(table: str) -> dict[str, int]:
    """The short inline tree's area; other routes replace it only when no larger."""
    tree = _inline_boolean(project_inputs(TruthTable(table)))
    plan = _tree_plan(tree, small=False, unit=_BOOLEAN_UNIT, short_runs=True)
    return {"short inline": plan.area}
