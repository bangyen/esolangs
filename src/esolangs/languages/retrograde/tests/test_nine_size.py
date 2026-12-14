"""Check the finite shared-route counts needed by the nine-input proof."""

from collections import Counter
from functools import cache
from itertools import combinations, pairwise

import pytest

from esolangs.languages.retrograde.tests.resource_witnesses import resource_tables
from tests.support.generator_support import evaluate_generated

# The tree must lose at most this much to beat the witness.
_LOSS = 69


def _price(index: int) -> int:
    return 2 * index.bit_length() + index.bit_count()


def _trie(indices: list[int], distance: int, bit: int) -> tuple[int, list[int]]:
    if len(indices) == 1:
        return 0, [distance]
    zero = [i for i in indices if not i >> bit & 1]
    one = [i for i in indices if i >> bit & 1]
    if not zero or not one:
        return _trie(zero or one, distance, bit + 1)
    cell = 5 - bit
    left, a = _trie(zero, cell, bit + 1)
    right, b = _trie(one, cell, bit + 1)
    return 9 + 2 * abs(distance - cell) + left + right, a + b


@cache
def _route(width: int) -> tuple[int, tuple[int, ...]]:
    cost, distances = _trie(list(range(width)), 0, 0)
    return 9 + 2 * cost, tuple(sorted(distances * 2, reverse=True))


def _stage(width: int, index_charge: int) -> int:
    cost, distances = _route(width)
    return cost + 2 * sum(distances[:-1]) + index_charge


@cache
def _generic(width: int, targets: int) -> int:
    prices = [_price(j) for j in range(targets)]
    return _stage(width, sum(prices) + (2 * width - targets) * max(prices))


@cache
def _distinct_pairs(width: int, targets: int) -> int:
    prices = sorted(_price(j) for j in range(targets))
    charge = 0
    for i in range(1, targets):
        high = targets - i
        refs = min(
            2 * width - i,
            width + min(width, high * (high - 1)),
            2 * high * (targets - 1),
        )
        charge += refs * (prices[i] - prices[i - 1])
    return _stage(width, charge)


def _h2_loss(pair: tuple[int, int]) -> int:
    left, right = pair
    if left == right:
        return {0: 23, 3: 18}.get(left, 14)
    if {left, right} == {0, 3}:
        return 14
    if left in (1, 2) and right in (1, 2):
        return 10
    return 0 if 3 in pair else 5


def _palettes() -> dict[tuple[int, int, int], int]:
    """Maximum h2 stage by width, number of dirty types and excess loss."""
    pairs = [(left, right) for left in range(4) for right in range(4)]
    bounds: dict[tuple[int, int, int], int] = {}
    for width in range(1, len(pairs) + 1):
        cost, distances = _route(width)
        for palette in combinations(pairs, width):
            losses = [_h2_loss(pair) for pair in palette]
            dirty = sum(loss > 0 for loss in losses)
            excess = sum(losses) - 5 * dirty
            if 5 * dirty + excess > _LOSS:
                continue
            refs = sorted(Counter(child for pair in palette for child in pair).values())
            prices = sorted(_price(j) for j in range(len(refs)))
            score = sum(a * b for a, b in zip(refs, prices, strict=True))
            cap = cost + 2 * sum(distances[: 2 * width - refs[0]]) + score
            key = width, dirty, excess
            bounds[key] = max(cap, bounds.get(key, 0))
    return bounds


def _near_full_h3(defects: int, width: int, targets: int) -> int:
    """Seven or eight clean parents, with at most one double-defect pair."""
    prices = [_price(j) for j in range(targets)]
    best = 0
    for clean in combinations(range(targets), 4):
        dirty = [j for j in range(targets) if j not in clean]
        clean_total = 4 * sum(prices[j] for j in clean)
        for clean_count in range(width - defects, 9):
            parents = width - clean_count
            clean_price = clean_total
            if clean_count == 7:
                clean_price -= prices[clean[0]] + prices[clean[1]]
            doubles: list[tuple[int, ...]] = [()]
            if parents < defects:
                doubles.extend(combinations(dirty, 2))
            for double in doubles:
                remaining = parents - bool(double)
                fixed = sum(prices[j] for j in double)
                pool: list[int] = []
                for j in dirty:
                    choices = [prices[c] + prices[j] for c in clean for _ in range(2)]
                    if j not in double:
                        first = [prices[c] + prices[j] for c in clean if c <= j + 1]
                        if not first:
                            break
                        chosen = max(first)
                        choices.remove(chosen)
                        fixed += chosen
                        remaining -= 1
                    pool.extend(choices)
                else:
                    if remaining >= 0:
                        best = max(
                            best,
                            clean_price
                            + fixed
                            + sum(sorted(pool, reverse=True)[:remaining]),
                        )
    return _stage(width, best)


@cache
def _edges(prices: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(
        sorted(
            (
                a + b
                for i, a in enumerate(prices)
                for j, b in enumerate(prices)
                if i != j
            ),
            reverse=True,
        )
    )


def _critical_h4() -> int:
    """Bound index price at 32 parents, eight clean and twelve dirty targets."""
    weights = [_price(j) for j in range(20)]
    ceiling = 0
    for clean in combinations(range(20), 8):
        dirty = [j for j in range(20) if j not in clean]
        dirty_price = sum(weights[j] for j in dirty)
        options = [sum(weights)] * 7
        # Raise the prices of cheap clean labels, then subtract one bonus per
        # label. Every registered label occurs, even if the top pairs omit it.
        for floor in range(14):
            price = {j: max(weights[j], floor) for j in clean}
            penalty = sum(price[j] - weights[j] for j in clean)
            edges = _edges(tuple(price.values()))
            companions = sorted(
                (
                    max((price[c] for c in clean if c <= j + 1), default=-1)
                    for j in dirty
                ),
                reverse=True,
            )
            for double in range(7):
                kept = companions[: 12 - 2 * double]
                if kept and kept[-1] < 0:
                    options[double] = -1
                elif floor == 0 or options[double] > 716:
                    bound = (
                        dirty_price + sum(edges[: 20 + double]) + sum(kept) - penalty
                    )
                    options[double] = (
                        bound if floor == 0 else min(bound, options[double])
                    )
            if max(options) <= 716:
                break
        ceiling = max(ceiling, *options)
    return ceiling


def _shortcut_cap(h3: int, h2: int, *, distinct: bool) -> int:
    widths = (1, 2, 4, 8, 16, 32, h3, h2, 4)
    return (
        154
        + 135
        + sum(
            max(
                (_distinct_pairs if distinct and depth == 5 else _generic)(m, u)
                for m in range(1, width + 1)
                for u in range(1, min(2 * m, targets) + 1)
            )
            for depth, (width, targets) in enumerate(pairwise(widths))
        )
    )


@pytest.mark.medium
def test_nine_input_size_certificate() -> None:
    """All tree profiles that could exceed the witness choose shorter sharing."""
    assert _shortcut_cap(10, 8, distinct=False) <= 4559
    assert _shortcut_cap(16, 11, distinct=True) <= 4559
    critical = _critical_h4()
    assert critical <= 716
    palettes = _palettes()
    fixed = 154 + 12 + 91 + 193 + 399 + 135
    for defects in range(_LOSS // 5 + 1):
        for width in range(1, 9 + defects):
            upper = max(
                max(_generic(m, parents) for m in range((parents + 1) // 2, 17))
                + (
                    _stage(parents, critical)
                    if (defects, width, parents) == (12, 20, 32)
                    else _distinct_pairs(parents, width)
                )
                for parents in range((width + 1) // 2, 33)
            )
            for (targets, dirty, excess), tail in palettes.items():
                if (
                    targets > 2 * width
                    or dirty > defects
                    or 5 * defects + excess > _LOSS
                ):
                    continue
                h3 = _generic(width, targets)
                if width >= defects + 7 and targets >= 5:
                    h3 = min(h3, _near_full_h3(defects, width, targets))
                assert fixed + upper + h3 + tail <= 4559, (defects, width, targets)


@pytest.mark.medium
def test_nine_input_size_witness() -> None:
    import esolangs

    table = resource_tables(9)[-1]
    assert len(esolangs.generate("Retrograde", table).source) == 4559
    assert evaluate_generated("Retrograde", table) == table
