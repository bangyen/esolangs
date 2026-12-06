"""Price the shared route whenever the tree exceeds 5,746 characters.

An equal-child shortcut at height three replaces a 70-character full
body with at most 30 characters. The higher shortcuts and constants
lose at least as much. The remaining loss is in the height-two tiles.
"""

from collections.abc import Iterator
from functools import cache
from itertools import combinations, pairwise, permutations

from .size_certificate import (
    _exact_stage,
    _h2_tail,
    _introduces,
    _loss,
    _prefix_sums,
    _stage,
    _weighted,
)

_TARGET = 5_746
_LOSS = 11 * (1 << 9) + 19 * 9 - 18 - _TARGET - 1
_EARLY = sum(_stage(a, b) for a, b in pairwise((1, 2, 4, 8, 16)))

type _Palette = tuple[int, ...]
type _Profile = tuple[int, _Palette, int, int, int, int, int]


@cache
def _upper_band(width, clean, refs):
    return max(
        _exact_stage(parent, width, clean, q)
        for parent in range((width + 1) // 2, 17)
        for q in range(width - clean, refs + 1)
    )


@cache
def _minimum_cover(palette: _Palette) -> tuple[int, ...]:
    """Minimum cost by dirty-pair count, covering each costly tile."""
    expensive = [tile for tile in palette if _loss(tile) >= 4]
    coverage = {tile: 1 << r for r, tile in enumerate(expensive)}
    full = (1 << len(expensive)) - 1
    costs = [{0: 0}] + [{} for _ in range(_LOSS)]
    for a in palette:
        for b in palette:
            weight = _loss(a) + _loss(b)
            if a == b or weight == 0:
                continue
            marks = coverage.get(a, 0) | coverage.get(b, 0)
            for count in range(_LOSS, 0, -1):
                target = costs[count]
                for old, amount in costs[count - 1].items():
                    score = amount + weight
                    mask = old | marks
                    if score < target.get(mask, _LOSS + 1):
                        target[mask] = score
    return tuple(cost.get(full, _LOSS + 1) for cost in costs)


@cache
def _paired_price(palette: _Palette, clean: int, dirty: int, budget: int) -> int:
    """Price dirty motifs jointly under their remaining loss budget."""
    size = len(palette)
    losses = [_loss(tile) for tile in palette]
    pairs = sorted(
        (losses[a] + losses[b], a, b)
        for a in range(size)
        for b in range(size)
        if a != b and losses[a] + losses[b]
    )
    prefix = _prefix_sums([weight for weight, _, _ in pairs])
    freq = [clean if loss == 0 else 0 for loss in losses]
    best = -1

    def bound(start, left, cash):
        nonlocal best
        if left == 0:
            if min(freq):
                best = max(
                    best, sum(rank * count for rank, count in enumerate(sorted(freq)))
                )
            return
        for i in range(start, len(pairs) - left + 1):
            if prefix[i + left] - prefix[i] > cash:
                break
            weight, a, b = pairs[i]
            freq[a] += 1
            freq[b] += 1
            bound(i + 1, left - 1, cash - weight)
            freq[a] -= 1
            freq[b] -= 1

    bound(0, dirty, budget)
    return best


@cache
def _coupled_tail(palette: _Palette, dirty: int, budget: int) -> int:
    """Bound the height-three and lower stages with one palette order."""
    losses = [_loss(tile) for tile in palette]
    choices = sorted(
        (losses[a] + losses[b], a, b)
        for a in range(len(palette))
        for b in range(len(palette))
        if a != b and losses[a] + losses[b]
    )
    prefix = _prefix_sums([weight for weight, _, _ in choices])
    orders = []
    for order in permutations(range(len(palette))):
        inverse = [order.index(k) for k in range(len(palette))]
        targets = [j for k in order for j in divmod(palette[k], 4)]
        ranks = {j: i for i, j in enumerate(dict.fromkeys(targets))}
        last = 17 + 32 * len(ranks) - 6 * sum(j.bit_count() for j in ranks)
        orders.append((inverse, last + 2 * sum(ranks[j] for j in targets)))

    @cache
    def best_for(frequency):
        return max(
            tail + 2 * sum(i * n for i, n in zip(order, frequency, strict=True))
            for order, tail in orders
        )

    frequency = [2 if loss == 0 else 0 for loss in losses]
    best = -1

    def search(start, left, cash):
        nonlocal best
        if not left:
            if min(frequency):
                best = max(best, best_for(tuple(frequency)))
            return
        for i in range(start, len(choices) - left + 1):
            if prefix[i + left] - prefix[i] > cash:
                break
            weight, a, b = choices[i]
            frequency[a] += 1
            frequency[b] += 1
            search(i + 1, left - 1, cash - weight)
            frequency[a] -= 1
            frequency[b] -= 1

    search(0, dirty, budget)
    return 9 + 34 + 36 * (dirty + 2 + len(palette)) + best if best >= 0 else 0


@cache
def _distinct_pair_cap(u, a, b, doubles, singles, pure):
    """Use the same dirty ranks for compulsory introductions and pair repeats."""
    dirty = tuple(j for j in range(u) if j not in (a, b))
    required_mask = (1 << max(0, a - 1)) - 1
    covers = {}
    for count in range(2, min(2 * doubles, len(dirty)) + 1):
        if count * (count - 1) < doubles:
            continue
        for cover in combinations(dirty, count):
            covered = sum(1 << j for j in cover)
            if covered & required_mask != required_mask:
                continue
            pairs = sorted(
                (i + j for i in cover for j in cover if i != j), reverse=True
            )
            covers[covered] = min(
                sum(pairs[:doubles]), sum(cover) + (2 * doubles - count) * cover[-1]
            )
    # Each dirty rank needing a singleton uses its first available clean
    # companion. If both can introduce it, charging the larger is valid
    # by swapping it with the optional use of that companion.
    compulsory = {j: a if j < b - 1 else b for j in dirty}
    prices = sorted(
        [
            (j + c, 1 << j if side == 0 and c == compulsory[j] else 0)
            for j in dirty
            for c in (a, b)
            for side in (0, 1)
        ],
        reverse=True,
    )
    best = -1
    for covered, double_price in covers.items():
        base = sum(j + c for j, c in compulsory.items() if not covered & (1 << j))
        left = singles - (len(dirty) - covered.bit_count())
        if left < 0:
            continue
        if left:
            for price, required in prices:
                if required and not covered & required:
                    continue
                base += price
                left -= 1
                if not left:
                    break
        if not left:
            best = max(best, pure * (a + b) + base + double_price)
    return best


@cache
def _ranked_prices(m, u, refs, expected_clean, parent_clean=-1, first_parent=-1):
    best = {}
    for clean in (expected_clean,):
        dirty = u - clean
        for pure in (
            (parent_clean,) if parent_clean >= 0 else range(3 if clean == 2 else 1)
        ):
            mixed = m - pure
            for q in (refs,):
                if not max(dirty, mixed) <= q <= 2 * mixed:
                    continue
                repeats = 2 * m - q - clean
                if repeats < 0:
                    continue
                doubles = q - mixed
                if clean == 0:
                    if not repeats:
                        best[-1] = max(
                            best.get(-1, 0), u * (u - 1) // 2 + (q - dirty) * (u - 1)
                        )
                    continue
                bcap = u - 1
                if pure and first_parent >= 0:
                    bcap = min(bcap, first_parent + min(doubles, first_parent) + 1)
                for a in range(min(u - 1, 2 * doubles + 1) + 1):
                    for b in range(a + 1, bcap + 1) if clean == 2 else (-1,):
                        late = doubles - a // 2
                        left = q - dirty
                        charge = 0
                        for rank in reversed(range(u)):
                            if rank in (a, b):
                                continue
                            count = min(
                                left, 2 * clean + (late if rank > a else doubles) - 1
                            )
                            charge += rank * count
                            left -= count
                        if left:
                            continue
                        if clean == 2:
                            low = max(0, max(0, b - 2 - 2 * doubles) + pure - 1)
                            if low > repeats:
                                continue
                            charge += low * a + (repeats - low) * b
                        else:
                            charge += repeats * a
                        price = u * (u - 1) // 2 + charge
                        if clean == 2 and not doubles:
                            # Charge the first companion before pricing
                            # the remaining distinct singleton pairs.
                            # A dirty label introduced before the pair
                            # registering the second clean label used the first one.
                            dirty_ranks = tuple(j for j in range(u) if j not in (a, b))
                            singles = [
                                amount
                                for j in dirty_ranks
                                for amount in (
                                    [j + a] + [j + b] * 2
                                    if j < b - 1
                                    else [j + a] * 2 + [j + b]
                                )
                            ]
                            early = sum(j < b - 1 for j in dirty_ranks)
                            coupled = (
                                sum(dirty_ranks)
                                + early * a
                                + (len(dirty_ranks) - early) * b
                                + pure * (a + b)
                                + sum(sorted(singles, reverse=True)[: q - dirty])
                            )
                            price = min(price, coupled)
                        if clean == 2 and parent_clean >= 0 and 0 < doubles <= 4:
                            tight = _distinct_pair_cap(
                                u, a, b, doubles, mixed - doubles, pure
                            )
                            if tight < 0:
                                continue
                            price = min(price, tight)
                        best[a] = max(best.get(a, 0), price)
    return tuple((a, 17 + 36 * m + 2 * price) for a, price in best.items())


@cache
def _ranked_head(width, clean, budget):
    peak = {}
    for parents in range((width + 1) // 2, 17):
        for refs in range(
            max(width - clean, parents - 2), min(budget, 2 * parents) + 1
        ):
            for first, price in _ranked_prices(parents, width, refs, clean):
                peak[first] = max(peak.get(first, 0), price)
    return tuple(peak.items())


def _profile_price(
    palette: _Palette, defects: int, h4: int, clean: int, dirty: int, refs: int
) -> int:
    h3 = dirty + clean
    tail = _h2_tail(palette)
    h3_cost = _stage(h3, len(palette), defects)
    band = _exact_stage(h4, h3, clean, refs)
    if _EARLY + _stage(16, h4, defects) + band + h3_cost + tail <= _TARGET:
        return 0
    # Beyond the distinct height-three motifs, each dirty reference
    # spends at least one loss. The remaining loss bounds repeats at h4.
    spent = _minimum_cover(palette)[dirty] + refs - dirty
    if spent > _LOSS:
        return 0
    head_options = [
        (pure, min(defects, h4 - pure + _LOSS - spent))
        for pure in range(3 if clean == 2 else 1)
        if h4 - pure <= refs
    ]
    prefix = (
        _EARLY
        + band
        + max(_upper_band(h4, pure, limit) for pure, limit in head_options)
    )
    if prefix + h3_cost + tail <= _TARGET:
        return 0
    budget = _LOSS - (refs - dirty)
    weight = _weighted(palette, clean, dirty, budget)
    if prefix + min(h3_cost, 17 + 36 * h3 + 2 * weight) + tail <= _TARGET:
        return 0
    peak = _paired_price(palette, clean, dirty, budget)
    if peak < 0:
        return 0
    lower_stages = min(h3_cost, 17 + 36 * h3 + 2 * peak) + tail
    if prefix + lower_stages <= _TARGET:
        return 0
    head = max(
        (
            _EARLY + head_price + band_price
            for pure, limit in head_options
            for first4, head_price in _ranked_head(h4, pure, limit)
            for _, band_price in _ranked_prices(h4, h3, refs, clean, pure, first4)
        ),
        default=0,
    )
    if head + lower_stages > _TARGET and clean == 2:
        lower_stages = min(lower_stages, _coupled_tail(palette, dirty, budget))
    return min(prefix, head) + lower_stages


def _profiles() -> Iterator[_Profile]:
    losses = [_loss(i) for i in range(16)]
    cheapest = _prefix_sums(losses)
    for width in range(2, 17):
        if cheapest[width] > _LOSS:
            return
        for palette in combinations(range(16), width):
            costs = [losses[i] for i in palette]
            if sum(costs) > _LOSS:
                continue
            defects = _LOSS - sum(max(0, loss - 1) for loss in costs)
            pair_costs = _prefix_sums(
                [
                    a + b
                    for i, a in enumerate(costs)
                    for j, b in enumerate(costs)
                    if i != j and a + b
                ]
            )
            for clean in range(3 if costs.count(0) == 2 else 1):
                pure_limit = 2 if clean == 2 else 0
                for dirty, used in enumerate(pair_costs):
                    if used > _LOSS:
                        break
                    h3 = dirty + clean
                    if not h3:
                        continue
                    maxrefs = min(defects, dirty + _LOSS - used)
                    cutoff = min(32, maxrefs + pure_limit)
                    gross = (
                        _EARLY
                        + _stage(16, cutoff, defects)
                        + _stage(cutoff, h3, defects)
                        + _stage(h3, width, defects)
                        + _h2_tail(palette)
                    )
                    if gross <= _TARGET:
                        continue
                    for h4 in range(max(1, (h3 + 1) // 2), cutoff + 1):
                        for refs in range(max(dirty, h4 - pure_limit), maxrefs + 1):
                            bound = _profile_price(
                                palette, defects, h4, clean, dirty, refs
                            )
                            if bound > _TARGET:
                                yield bound, palette, h4, h3, clean, dirty, refs


def _height_three_pairs(
    palette: _Palette, dirty: int, budget: int
) -> list[list[tuple[int, int]]]:
    pool = sorted(
        (_loss(a) + _loss(b), a, b)
        for a in palette
        for b in palette
        if a != b and _loss(a) + _loss(b)
    )
    clean = [
        (a, b) for a in palette for b in palette if a != b and not (_loss(a) + _loss(b))
    ]
    prefix = _prefix_sums([cost for cost, a, b in pool])

    def extend(start, left, cash, mixed):
        if not left:
            result = clean + mixed
            if {k for pair in result for k in pair} == set(palette):
                yield result
            return
        for i in range(start, len(pool) - left + 1):
            if prefix[i + left] - prefix[i] > cash:
                break
            weight, a, b = pool[i]
            yield from extend(i + 1, left - 1, cash - weight, [*mixed, (a, b)])

    return list(extend(0, dirty, budget, []))


def _ordered_tail_cost(plan: list[tuple[int, int]], order: _Palette) -> int:
    refs = [part for tile in order for part in divmod(tile, 4)]
    h1 = {part: i for i, part in enumerate(dict.fromkeys(refs))}
    tail = 17 + 32 * len(h1) - 6 * sum(j.bit_count() for j in h1)
    rank = {k: i for i, k in enumerate(order)}
    charge = sum(rank[t] for pair in plan for t in pair) + sum(h1[j] for j in refs)
    return 9 + 34 + 36 * (len(plan) + len(order)) + tail + 2 * charge


@cache
def _ordered_tail(palette: _Palette, dirty: int, budget: int, first_clean: int) -> int:
    """Use only height-two orders reachable from the height-three motifs."""
    cap = 0
    for pairs in _height_three_pairs(palette, dirty, budget):
        clean = [pair for pair in pairs if not sum(map(_loss, pair))]
        if first_clean == 0:
            prefixes = clean
        elif first_clean == 1:
            prefixes = [
                tuple(dict.fromkeys((*pair, *companion)))
                for pair in pairs
                if pair not in clean
                for companion in clean
            ]
        else:
            prefixes = [()]
        for order in permutations(palette):
            if any(
                order[: len(prefix)] == prefix for prefix in prefixes
            ) and _introduces(pairs, order):
                cap = max(cap, _ordered_tail_cost(pairs, order))
    return cap


def check_nine_input_size_ceiling() -> None:
    """Every tree that exceeds the witness has a shorter shared layout."""
    for gross, palette, h4, h3, clean, dirty, refs in _profiles():
        # The coarse prices leave only this tight palette. Keep the
        # final price coupled to the ranks that can actually be introduced.
        assert (palette, h3, clean, dirty, refs) == (
            (2, 6, 8, 9, 11, 14),
            14,
            2,
            12,
            30,
        )
        assert h4 in (31, 32)
        cap = 0
        for pure in (1, 2):
            # All loss is spent in the two lowest priced bands.
            assert _minimum_cover(palette)[dirty] + refs - dirty == _LOSS
            for first4, head_price in _ranked_head(h4, pure, h4 - pure):
                head = head_price
                if h4 == 31:
                    # Sixteen ordered pairs reach 31 targets. Repeating
                    # index 30 would put it in both slots of the last pair.
                    head = min(head, 17 + 36 * 16 + 2 * (sum(range(31)) + 29))
                for first3, band in _ranked_prices(h4, h3, refs, clean, pure, first4):
                    tail = _ordered_tail(
                        palette,
                        dirty,
                        _LOSS - (refs - dirty),
                        first3 if h4 == 32 else -1,
                    )
                    cap = max(cap, _EARLY + head + band + tail)
        assert cap <= _TARGET, (h4, gross, cap)
