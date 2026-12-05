"""Price shared routes above the thirteen- through fifteen-input witnesses."""

from functools import cache
from itertools import pairwise

from esolangs.languages.monotonic_boolfuck.generator import (
    _LEAF,
    _PAIR,
    _READ,
    _consume,
)


def check_size_bound(n: int) -> int:
    """Price shared routes for trees above the measured source maximum."""
    costs = tuple(
        len(_tile_body(f"{value:04b}").replace("><", "")) for value in range(16)
    )
    assert costs == (28, 66, 76, 59, 66, 35, 83, 66, 76, 83, 45, 76, 59, 66, 76, 28)
    defects = 6 * n - 59
    loss = 7 * defects - 1
    source = 53 * (1 << n) // 2 - 21 - 7 * defects

    # A skipped branch adds at most ten characters of consumption to
    # one child, so its loss exceeds the sum of both child losses.
    # A constant spends at most 8h+14, leaving the sum of h2 losses.
    for height in range(3, n + 1):
        tiles = 1 << (height - 2)
        assert 106 * tiles - 23 - (8 * height + 14) >= 55 * tiles

    # A higher node combining equal parity children is an additional
    # mark costing at least 23+83-10 = 96. It has no descendant marks.
    coarse = (14, 18, 24)[n - 13]
    assert (loss - (96 - 7)) // 7 <= coarse
    assert _loose_shared_price(n, coarse + 2) < source

    # Without higher marks every dirty parent has a dirty child.
    # Group the lower budgets at their greatest width and largest
    # height-two palette. Price the last budget at its own palette.
    budgets = ((defects - 2, coarse + 1), (defects - 1, defects - 1))
    prices = [
        _shared_price(n, budget, min(16, 6 + (loss - 7 * minimum) // 10))
        for budget, minimum in budgets
    ]
    assert max(prices) == (198_672, 433_218, 850_391)[n - 13] < source
    return source


def _tile_body(tile: str, pending: int = 0) -> str:
    if len(set(tile)) == 1:
        return _consume(pending + len(tile).bit_length() - 1) + _LEAF[int(tile[0])]
    if len(tile) == 2:
        return _consume(pending) + _READ + _PAIR[int(tile[0])]
    left, right = tile[:2], tile[2:]
    if left == right:
        return _tile_body(left, pending + 1)
    return f"{_consume(pending)}{_READ}[>>{_tile_body(right)}>]>[>{_tile_body(left)}>]"


def _band_fixed(parents: int, padding: int) -> int:
    stride = parents + padding
    return (
        parents * (stride + 1)
        + parents * (19 - 2 * parents)
        + (2 * stride - 1) * parents * (parents + 1) // 2
    )


def _any_targets(parents: int, children: int) -> int:
    return children * (children - 1) // 2 + (2 * parents - children) * (children - 1)


def _loose_shared_price(n: int, width: int) -> int:
    padding = width + 3
    caps = [min(1 << depth, width) for depth in range(n - 1)] + [4, 2]
    total = padding + 18
    for depth, (parents, children) in enumerate(pairwise(caps)):
        targets = (
            min(4, 2 * parents) if depth == n - 1 else _any_targets(parents, children)
        )
        total += _band_fixed(parents, padding) + targets * (children + padding)
    return total


@cache
def _ranks(
    parent_count: int,
    clean_parents: int,
    first_clean_parent: int,
    child_count: int,
    clean_children: int,
    dirty_refs: int,
) -> tuple[tuple[int, int], ...]:
    """Upper target charges indexed by the first clean child."""
    dirty_children = child_count - clean_children
    dirty_repeats = dirty_refs - dirty_children
    clean_repeats = 2 * parent_count - dirty_refs - clean_children
    double = dirty_refs - (parent_count - clean_parents)
    singleton = parent_count - clean_parents - double
    if (
        min(dirty_repeats, clean_repeats, double) < 0
        or singleton > 2 * clean_children * dirty_children
        or double > dirty_children**2
    ):
        return ()
    introductions = child_count * (child_count - 1) // 2
    firsts = introductions + dirty_repeats * (child_count - 1)
    if clean_children == 0:
        return ((-1, firsts),) if not clean_repeats else ()

    second_cap = child_count - 1
    if clean_parents:
        # Both clean children are present by the first clean parent.
        # Before it each parent introduces at most one dirty child,
        # plus one more if it is double.
        second_cap = min(
            second_cap, first_clean_parent + min(double, first_clean_parent) + 1
        )
    prices = []
    for a in range(min(child_count - 1, 2 * double + 1) + 1):
        if clean_children == 1:
            prices.append((a, firsts + clean_repeats * a))
            continue
        peak = -1
        for b in range(a + 1, second_cap + 1):
            low = max(0, clean_parents - 1, b - 3 - 2 * double + clean_parents)
            if low <= clean_repeats:
                peak = max(peak, firsts + low * a + (clean_repeats - low) * b)
        if peak >= 0:
            prices.append((a, peak))
    return tuple(prices)


def _shared_price(n: int, defects: int, h2_cap: int) -> int:
    padding = defects + 5
    states = {(1, 0, defects, -1): 0}
    for depth in range(1, n - 1):
        cap = h2_cap if depth == n - 2 else 1 << depth
        following: dict[tuple[int, int, int, int], int] = {}
        for (parents, clean, remaining, first), size in states.items():
            fixed = size + _band_fixed(parents, padding)
            for children in range(1, min(2 * parents, cap, defects + 2) + 1):
                for child_clean in (2,) if clean else range(3):
                    if children < child_clean:
                        continue
                    distinct_dirty = children - child_clean
                    for refs in range(
                        max(parents - clean, distinct_dirty),
                        min(remaining, 2 * (parents - clean)) + 1,
                    ):
                        loss = remaining - (refs - distinct_dirty)
                        for child_first, charge in _ranks(
                            parents, clean, first, children, child_clean, refs
                        ):
                            key = (children, child_clean, loss, child_first)
                            cost = fixed + charge * (children + padding)
                            following[key] = max(following.get(key, 0), cost)
        # A later first clean rank only raises the next band's cap.
        # At fixed widths, greater remaining loss, rank and cost dominate.
        states = {}
        peaks: dict[tuple[int, int], list[int]] = {}
        for key, cost in sorted(following.items(), reverse=True):
            children, clean, _, first = key
            scores = peaks.setdefault((children, clean), [-1] * (children + 1))
            rank = first + 1
            if cost > scores[rank]:
                states[key] = cost
                for earlier in range(rank, -1, -1):
                    if scores[earlier] >= cost:
                        break
                    scores[earlier] = cost

    return max(
        size
        + _band_fixed(parents, padding)
        + _any_targets(parents, children) * (children + padding)
        + _band_fixed(children, padding)
        + min(4, 2 * children) * (2 + padding)
        + padding
        + 18
        for (parents, _, _, _), size in states.items()
        for children in range(1, min(4, 2 * parents) + 1)
    )
