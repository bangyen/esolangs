"""Finite overlap proof for the 32-parent level of the nine-input fold."""

from itertools import product

import pytest

type Masks = tuple[int, ...]


def _cuts(width: int) -> list[Masks]:
    """Child bitmasks covered at each rail by a maximal vertical cut."""
    rails = [8 * parent + offset for parent in range(32) for offset in (-2, 2)]
    cuts = {
        tuple(
            sum(
                1 << j
                for j in range(width)
                if min(rail, 8 * j) - 1 <= cut <= max(rail, 8 * j) + 1
            )
            for rail in rails
        )
        for cut in range(-3, 252)
    }
    return [
        a
        for a in cuts
        if not any(
            a != b and all(i & ~j == 0 for i, j in zip(a, b, strict=True)) for b in cuts
        )
    ]


def _prefix(
    scores: dict[int, int], arrival: Masks, join: Masks, parent: int, width: int
) -> dict[int, int]:
    """Extend the prefix by a parent that discovers zero, one or two children."""
    left, right = 2 * parent, 2 * parent + 1
    following: dict[int, int] = {}
    for known, score in scores.items():
        old = (1 << known) - 1
        lo, hi = join[left] & old, join[right] & old
        new = 1 << known
        if known:
            # A diagonal has only a left rail. Two hits need distinct children.
            gain = int(bool(lo or (known > 1 and hi))) + int(
                bool(lo and hi and (lo | hi).bit_count() > 1)
            )
            following[known] = max(following.get(known, 0), score + gain)
        if known < width:
            gain = int(bool(arrival[left] & new)) + bool(hi)
            if known:
                gain = max(gain, int(bool(lo)) + bool(arrival[right] & new))
            following[known + 1] = max(following.get(known + 1, 0), score + gain)
        if known + 2 <= width:
            gain = int(bool(arrival[left] & new)) + bool(arrival[right] & (new << 1))
            following[known + 2] = max(following.get(known + 2, 0), score + gain)
    return {k: v for k, v in following.items() if k * k >= parent + 1}


def _suffix(
    width: int, start: int, arrival: Masks, join: Masks, scores: dict[int, int]
) -> int:
    """Bound the suffix using distinct parent pairs, then credit new arrivals."""
    length = 32 - start
    # A span can cover the join cut somewhere in the suffix only if one
    # of its two extreme source rails covers it (separately for each arm).
    left = join[2 * start] | join[-2]
    right = join[2 * start + 1] | join[-1]
    two = left.bit_count() * right.bit_count() - (left & right).bit_count()
    hits = width * left.bit_count() + (width - 1) * right.bit_count()
    one = hits - 2 * two
    repeated = 2 * min(length, two) + min(one, max(0, length - two))
    # Each unseen child can supply one extra hit by replacing a join with
    # its first arrival. Exclude children whose joins already always hit.
    always = join[2 * start] & join[2 * start + 1] & join[-2] & join[-1]
    bonus = (arrival[2 * start] | arrival[-1]) & ~always
    return max(v + repeated + (bonus >> k).bit_count() for k, v in scores.items())


@pytest.mark.medium
@pytest.mark.parametrize("width", [13, 14, 15, 16])
def test_nine_input_joint_lane_bound(width: int) -> None:
    """Every arrival/join cut pair has at most 74-width simultaneous hits."""
    cuts = _cuts(width)
    for arrival, join in product(cuts, repeat=2):
        scores = {0: 0}
        for parent in range(32):
            if _suffix(width, parent, arrival, join, scores) <= 74 - width:
                break
            scores = _prefix(scores, arrival, join, parent, width)
        else:
            assert scores[width] <= 74 - width
