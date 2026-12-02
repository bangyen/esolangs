"""Base cases for the projected-inline area induction."""

from itertools import combinations, product

from .formulas import Box, _chain, _fork, _maximal
from .resource_witnesses import _PIXEL_DIGITS

_EMPTY: Box = (0, 0, 0, 0)
_TEN = ((288, 136), (136, 480), (240, 184), (224, 272))


def _box(h: int, w: int) -> Box:
    return 10 - h, h + 6, 2 - w, w - 2


def _contains(outer: Box, inner: Box) -> bool:
    return all(a <= b for a, b in zip(outer[::2], inner[::2], strict=True)) and all(
        a >= b for a, b in zip(outer[1::2], inner[1::2], strict=True)
    )


def _leaves(tail: int) -> dict[str, Box]:
    drain = ">" + "i" * tail + "<" if tail else ""
    return {
        a + b: _fork(_chain(drain + lo, _EMPTY), _chain(drain + hi, _EMPTY))
        for a, lo in (("0", "o"), ("1", "+o"))
        for b, hi in (("1", "o"), ("0", "-o"))
    }


def test_ten_input_projection_envelopes() -> None:
    for count in range(1, 11):
        for kept in combinations(range(10), count):
            level = _maximal(set(_leaves(9 - kept[-1]).values()))
            for i in reversed(range(count - 1)):
                stem = ">" + "i" * (kept[i + 1] - kept[i])
                branches = _maximal({_chain(stem, b) for b in level})
                level = _maximal({_fork(a, b) for a, b in product(branches, repeat=2)})
            roots = [_chain("i" * (1 + kept[0]), box) for box in level]
            # One envelope must cover both arms for this same projection.
            assert any(all(_contains(_box(h, w), b) for b in roots) for h, w in _TEN)


def test_kept_and_ignored_prefix_induction() -> None:
    pairs: tuple[tuple[int, int], ...] = _TEN
    for _ in range(2):
        following = [(w, 2 * h) for h, w in pairs]
        for h, w in pairs:
            body = _chain(">", _box(h, w))
            assert _chain("i", _fork(body, body)) == _box(w, 2 * h)
            assert any(x >= h + 6 and y >= w for x, y in following)
        # Both the area and its leading coefficient are maximal at index one.
        h, w = pairs[1]
        assert all(
            h * w >= x * y and (h - 1) * (w - 1) >= (x - 1) * (y - 1) for x, y in pairs
        )
        pairs = tuple(following)


def test_pixel_digits_have_the_extremal_box() -> None:
    pairs = {s: _chain(">i", b) for s, b in _leaves(1).items()}
    boxes = {_chain("i", _fork(pairs[d[:2]], pairs[d[2:]])) for d in _PIXEL_DIGITS}
    assert boxes == {(-20, 36, -15, 15)}
    (root,) = boxes
    for _ in range(7):
        arm = _chain(">", root)
        root = _chain("i", _fork(arm, arm))
    assert root == _box(*_TEN[1])
