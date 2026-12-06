"""Local palette and reference counts for the eight-input source bound."""

from functools import cache
from itertools import combinations, pairwise, permutations

_LOSS = 20


@cache
def _loss(value: int) -> int:
    from esolangs.languages.dragon_eater_67_loves_eating_children.generator import (
        _LAST,
        _cancel,
        _constant,
        _tree,
    )

    left, right = divmod(value, 4)
    if value in (0, 15):
        return 26 - len(_constant(value // 15, 2))
    if left == right:
        # The standalone template trims a final climb, unlike an embedded tile.
        literal = _LAST[left >> 1, left & 1]
        return 26 - len(_cancel(",,v" + literal + "^"))
    return 64 - len(_tree(f"{value:04b}").source)


def _firsts(m: int, u: int) -> int:
    return u * (u - 1) // 2 + (2 * m - u) * (u - 1)


@cache
def _stage(width: int, targets: int, defects: int | None = None) -> int:
    return max(
        17
        + 36 * m
        + 2 * (_firsts(m, u) if defects is None else _repeats(m, u, defects))
        for m in range(1, width + 1)
        for u in range(1, min(2 * m, targets) + 1)
    )


def _repeats(m: int, u: int, defects: int) -> int:
    best = 0
    for clean in range(min(2, u) + 1):
        dirty = u - clean
        for pure in range(3 if clean == 2 else 1):
            mixed = m - pure
            if mixed < 0:
                continue
            for refs in range(max(dirty, mixed), min(defects, 2 * mixed) + 1):
                repeats = 2 * m - refs - clean
                if repeats < 0:
                    continue
                double = refs - mixed
                firsts = u * (u - 1) // 2 + (refs - dirty) * (u - 1)
                if clean == 0 and repeats == 0:
                    best = max(best, firsts)
                elif clean == 1:
                    best = max(best, firsts + repeats * min(u - 1, 2 * double + 1))
                elif clean == 2:
                    for b in range(1, u):
                        low = max(0, max(0, b - 2 - 2 * double) + pure - 1)
                        if low <= repeats:
                            a = min(b - 1, 2 * double + 1)
                            best = max(best, firsts + low * a + (repeats - low) * b)
    return min(best, _firsts(m, u))


@cache
def _exact_stage(m: int, u: int, clean: int, refs: int) -> int:
    """Price distinct ordered pairs with the actual clean and dirty widths."""
    dirty = u - clean
    peak = -1
    for pure in range(3 if clean == 2 else 1):
        mixed = m - pure
        doubles = refs - mixed
        dirty_repeats = refs - dirty
        clean_repeats = 2 * m - refs - clean
        if not 0 <= doubles <= mixed or dirty_repeats < 0 or clean_repeats < 0:
            continue
        firsts = u * (u - 1) // 2
        if clean == 0:
            if not clean_repeats:
                peak = max(peak, firsts + dirty_repeats * (u - 1))
            continue
        for a in range(min(u - 1, 2 * doubles + 1) + 1):
            for b in range(a + 1, u) if clean == 2 else (-1,):
                # A late dirty label cannot use doubles that introduced
                # the first a dirty labels before or beside the first clean.
                late_doubles = doubles - a // 2
                remaining = dirty_repeats
                charge = 0
                for rank in reversed(range(u)):
                    if rank in (a, b):
                        continue
                    available = late_doubles if rank > a else doubles
                    count = min(remaining, 2 * clean + available - 1)
                    charge += rank * count
                    remaining -= count
                if remaining:
                    continue
                if clean == 2:
                    low = max(0, max(0, b - 2 - 2 * doubles) + pure - 1)
                    if low > clean_repeats:
                        continue
                    charge += low * a + (clean_repeats - low) * b
                else:
                    charge += clean_repeats * a
                peak = max(peak, firsts + charge)
    return 17 + 36 * m + 2 * peak if peak >= 0 else 0


def _prefix_sums(values: list[int]) -> list[int]:
    out = [0]
    for value in sorted(values):
        out.append(out[-1] + value)
    return out


@cache
def _weighted(palette: tuple[int, ...], clean: int, dirty: int, budget: int) -> int:
    """Price the top r indices by their minimum cost in distinct child pairs."""
    loss = {tile: _loss(tile) for tile in palette}
    out = 0
    for r in range(1, len(palette)):
        peak = 0
        for labels in combinations(palette, r):
            top = set(labels)
            pure = sum(not loss[tile] for tile in top)
            pools: tuple[list[int], list[int], list[int]] = ([], [], [])
            for left in palette:
                for right in palette:
                    cost = loss[left] + loss[right]
                    if left != right and cost:
                        pools[(left in top) + (right in top)].append(cost)
            none, one, two = map(_prefix_sums, pools)
            for b in range(min(dirty, len(two) - 1) + 1):
                for a in range(min(dirty - b, len(one) - 1) + 1):
                    z = dirty - a - b
                    if z < len(none) and none[z] + one[a] + two[b] <= budget:
                        peak = max(peak, clean * pure + a + 2 * b)
        out += peak
    return out


def _h2_tail(palette: tuple[int, ...]) -> int:
    refs = [
        sum(part == j for tile in palette for part in divmod(tile, 4)) for j in range(4)
    ]
    h1 = [j for j, n in enumerate(refs) if n]
    target = sum(i * n for i, n in enumerate(sorted(refs[j] for j in h1)))
    # Every tile in these palettes refers to the frequent literal. The
    # first tile introduces it at index zero or one.
    if all(2 in divmod(tile, 4) for tile in palette):
        others = sorted(refs[j] for j in h1 if j != 2)
        indices = (0, *range(2, len(h1)))
        target = min(
            target, refs[2] + sum(i * n for i, n in zip(indices, others, strict=True))
        )
    last = 17 + 32 * len(h1) - 6 * sum(j.bit_count() for j in h1)
    return 9 + 17 + 36 * len(palette) + 2 * target + last


def _introduces(pairs: list[tuple[int, int]], order: tuple[int, ...]) -> bool:
    reachable = {0}
    for count in range(len(order)):
        if count not in reachable:
            continue
        seen = order[:count]
        for pair in pairs:
            new = tuple(tile for tile in pair if tile not in seen)
            if new == order[count : count + len(new)]:
                reachable.add(count + len(new))
    return len(order) in reachable


@cache
def _joint_tail(palette: tuple[int, ...], clean: int, dirty: int, refs: int) -> int:
    """Price both tail transitions with the same index order."""
    loss = {tile: _loss(tile) for tile in palette}
    pairs = [(a, b) for a in palette for b in palette if a != b]
    pure = [pair for pair in pairs if sum(loss[tile] for tile in pair) == 0]
    mixed = [pair for pair in pairs if pair not in pure]
    budget = _LOSS - (refs - dirty)
    pricey = [cost for cost in loss.values() if cost >= 4]
    if pricey:
        cheap = _prefix_sums(
            [loss[a] + loss[b] for a, b in mixed if max(loss[a], loss[b]) < 4]
        )
        fewest = max((len(pricey) + 1) // 2, dirty - len(cheap) + 1)
        # Each pricey tile must occur. Every additional pair with a
        # pricey child spends at least the cheapest such child's loss.
        if all(
            sum(pricey) + max(0, k - len(pricey)) * min(pricey) + cheap[dirty - k]
            > budget
            for k in range(fewest, dirty + 1)
        ):
            return 0
    best = 0
    for chosen in combinations(mixed, dirty):
        if sum(loss[tile] for pair in chosen for tile in pair) > budget:
            continue
        for clean_pairs in combinations(pure, clean):
            motifs = [*clean_pairs, *chosen]
            if len({tile for pair in motifs for tile in pair}) != len(palette):
                continue
            for order in permutations(palette):
                if not _introduces(motifs, order):
                    continue
                ix = {tile: j for j, tile in enumerate(order)}
                targets = [part for tile in order for part in divmod(tile, 4)]
                h1 = {part: j for j, part in enumerate(dict.fromkeys(targets))}
                charge = sum(ix[tile] for pair in motifs for tile in pair)
                last = 17 + 32 * len(h1) - 6 * sum(j.bit_count() for j in h1)
                best = max(
                    best, last + 2 * (charge + sum(h1[part] for part in targets))
                )
    return 9 + 2 * 17 + 36 * (clean + dirty + len(palette)) + best


def check_eight_input_size_ceiling() -> None:
    """An expensive tree must share to at most 2929 in every palette profile."""
    all_losses = [_loss(i) for i in range(16)]
    assert all_losses == [20, 8, 0, 5, 8, 24, 4, 9, 0, 4, 16, 1, 5, 9, 1, 21]
    cheap = sorted(all_losses)
    for width in range(2, 17):
        if sum(cheap[:width]) > _LOSS:
            break
        for palette in combinations(range(16), width):
            loss = [all_losses[i] for i in palette]
            if sum(loss) > _LOSS:
                continue
            defects = _LOSS - sum(max(0, ell - 1) for ell in loss)
            choices = _prefix_sums(
                [
                    a + b
                    for i, a in enumerate(loss)
                    for j, b in enumerate(loss)
                    if i != j and a + b
                ]
            )
            tail = _h2_tail(palette)
            for clean in range(3 if loss.count(0) == 2 else 1):
                for dirty, used in enumerate(choices):
                    if used > _LOSS:
                        break
                    h3 = clean + dirty
                    if not h3:
                        continue
                    for h4 in range((h3 + 1) // 2, min(16, 2 + defects) + 1):
                        pure = 2 if clean == 2 else 0
                        budget = _LOSS - max(0, h4 - pure - dirty)
                        if used > budget:
                            continue
                        refs = min(defects, dirty + _LOSS - used)
                        prefix = sum(_stage(a, b) for a, b in pairwise((1, 2, 4, 8)))
                        prefix += _stage(8, h4, defects)
                        h4_cost = {
                            q: _exact_stage(h4, h3, clean, q)
                            for q in range(max(dirty, h4 - pure), refs + 1)
                        }
                        head = prefix + max(h4_cost.values(), default=0)
                        h3_cost = _stage(h3, width, defects)
                        if head + h3_cost + tail <= 2929:
                            continue
                        h3_cost = min(
                            h3_cost,
                            17 + 36 * h3 + 2 * _weighted(palette, clean, dirty, budget),
                        )
                        if head + h3_cost + tail <= 2929:
                            continue
                        for q, cost in h4_cost.items():
                            if prefix + cost + h3_cost + tail <= 2929:
                                continue
                            cap = prefix + cost + _joint_tail(palette, clean, dirty, q)
                            assert cap <= 2929, (palette, h4, clean, dirty, q, cap)
