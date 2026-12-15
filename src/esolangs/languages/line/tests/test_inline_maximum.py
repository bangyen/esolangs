"""Base cases for the projected-inline area induction."""

from itertools import combinations

import pytest

from esolangs.generation.projection import InputProjection
from esolangs.languages.line.generator import _inline_boolean
from esolangs.languages.line.generator.render import _UNIT
from esolangs.languages.line.generator.tree_layout import tree_extents

from .formulas import Box, _chain, _fork, _pixels, inline_boxes
from .resource_witnesses import _pixel_digit

_TEN = ((60, 200), (88, 184), (160, 176))


def _box(h: int, w: int) -> Box:
    return 9 - h, h + 5, 2 - w, w - 2


def _contains(outer: Box, inner: Box) -> bool:
    return all(a <= b for a, b in zip(outer[::2], inner[::2], strict=True)) and all(
        a >= b for a, b in zip(outer[1::2], inner[1::2], strict=True)
    )


@pytest.mark.parametrize("n", range(6, 10))
def test_small_projection_ceiling(n: int) -> None:
    area = max(
        (bottom - top + 2) * (right - left + 2) * _UNIT**2
        for count in range(n + 1)
        for kept in combinations(range(n), count)
        for top, bottom, left, right in inline_boxes(n, kept)
    )
    assert area == _pixels(n, "")


@pytest.mark.medium
def test_ten_input_projection_envelopes() -> None:
    for count in range(11):
        for kept in combinations(range(10), count):
            roots = inline_boxes(10, kept)
            assert any(all(_contains(_box(h, w), b) for b in roots) for h, w in _TEN)


def test_kept_and_ignored_prefix_induction() -> None:
    pairs: tuple[tuple[int, int], ...] = _TEN
    for _ in range(2):
        following = [(w, 2 * h) for h, w in pairs]
        for h, w in pairs:
            body = _box(h, w)
            assert _chain("i", _fork(body, body)) == _box(w, 2 * h)
            assert any(x >= h + 5 and y >= w for x, y in following)
        # Both the area and its leading coefficient are maximal at the last index.
        h, w = pairs[-1]
        assert all(
            h * w >= x * y and (h - 1) * (w - 1) >= (x - 1) * (y - 1) for x, y in pairs
        )
        pairs = tuple(following)


def test_pixel_digits_have_the_extremal_box() -> None:
    boxes = set()
    for digit in range(4):
        graph = _inline_boolean(InputProjection(3, (0, 1, 2), _pixel_digit(digit)))
        boxes.add(tree_extents(graph, short_runs=True)[id(graph)])
    root = _box(11, 20)
    assert root in boxes
    assert all(_contains(root, box) for box in boxes)
    for _ in range(7):
        root = _chain("i", _fork(root, root))
    assert root == _box(*_TEN[-1])
