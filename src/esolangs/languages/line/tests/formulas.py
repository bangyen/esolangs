"""Independent projected-inline geometry and mixed command bounds."""

from itertools import combinations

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


def _chain(ops: str, tail: Box) -> Box:
    """Box of ``ops`` drawn one after another, then ``tail`` from where they end."""
    for op in reversed(ops):
        points = [(0, 0)]
        y = x = 0
        for (dy, dx), steps in _op_segments(op, 1):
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


def _pixels(n: int, _: str) -> int:
    """Bound projected shapes with one globally consistent ignored-input budget."""
    # A physical ignored read cannot pad several stems and the drain.
    # This restricts the old envelope, retaining its O(2**n) ceiling.
    nothing: Box = (0, 0, 0, 0)
    boxes = [_chain("i" * n + ">" + "+" * bit + "o", nothing) for bit in (0, 1)]
    fold_units = 0
    for m in range(1, n + 1):
        for kept in combinations(range(n), m):
            if n == 6 and kept == (0, 1, 2, 3, 4):
                # Ignoring the last bit bounds level widths by 1,2,4,8,4,2,2.
                # Five essential forks force a join before the two terminals.
                # Columns are 8 apart with two units of overhang on either side.
                # Each transition adds 24 units plus two per routing lane.
                # At width eight the first three levels form an unshared tree:
                # their ordered first arrivals occupy 2,3,5 lanes. Otherwise
                # count one lane per incoming edge (four masks give six edges).
                fold_units = max(54 * (22 + 144 + 2 * 38), 62 * (22 + 144 + 2 * 34))
                continue
            if n == 8 and kept == tuple(range(7)):
                # Level widths are at most 1,2,4,8,16,16,4,2,2:
                # only four projected rows remain at depth five. Each
                # source needs at most two lanes, and the final ignored
                # read has one outgoing edge per source.
                lanes = 2 + 4 + 8 + 16 + 32 + 32 + 8 + 2
                fold_units = 126 * (22 + 8 * 24 + 2 * lanes)
                continue
            trailing = n - kept[-1] - 1
            drain = ">" + "i" * trailing + "<" if trailing else ""
            zero = {_chain(drain + leaf, nothing) for leaf in ("o", "+o")}
            one = {_chain(drain + leaf, nothing) for leaf in ("o", "-o")}
            level = _maximal({_fork(a, b) for a in zero for b in one})
            for depth in range(m - 2, -1, -1):
                stem = ">" + "i" * (kept[depth + 1] - kept[depth])
                stems = _maximal({_chain(stem, box) for box in level})
                level = _maximal({_fork(a, b) for a in stems for b in stems})
            boxes.extend(_chain("i" * (kept[0] + 1), box) for box in level)
    # Leaf choices are independent; the smaller complete fold can still win.
    inline_units = max((b[1] - b[0] + 2) * (b[3] - b[2] + 2) for b in boxes)
    return max(inline_units, fold_units) * _UNIT**2
