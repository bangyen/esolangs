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


@cache
def _repeats(m: int, u: int, defects: int) -> int:
    """Max distinct-pair charge at one stage, given a defects budget.

    Pure in (m, u, defects); cached because _stage re-derives the same
    (m, u, defects) triples across its (width, targets, defects) keys.
    Closed forms per clean value (verified against the loop version on
    ~18k triples in notes/dragon10_repeats17.py):
    - clean 0: only refs = 2m contributes;
    - clean 1: concave quadratic in k = refs - m, vertex (u+2m-4)/4,
      constant _firsts once 2k+1 >= u-1;
    - clean 2: per refs, the b-max is O(1) — the low==0/1 boundary, or
      the vertex (m+3d+2)/2 of the concave quadratic in b.
    """
    best = 0
    c0 = u * (u - 1) // 2
    f = _firsts(m, u)
    # clean = 0: pure 0, mixed m, dirty u; only refs = 2m contributes.
    if 2 * m <= defects and 2 * m >= u:
        best = max(best, c0 + (2 * m - u) * (u - 1))
    # clean = 1: pure 0, mixed m, dirty u-1; refs in [max(u-1,m), min(defects,2m-1)].
    if u >= 1:
        lo = max(u - 1, m)
        hi = min(defects, 2 * m - 1)
        if lo <= hi:
            k_lo, k_hi = lo - m, hi - m
            # Regime B: 2k+1 >= u-1, i.e. k >= (u-1)//2: constant _firsts.
            if k_hi >= max(k_lo, (u - 1) // 2):
                best = max(best, f)
            # Regime A: k <= (u-3)//2: const + k(u+2m-4) - 2k^2.
            a_hi = min(k_hi, (u - 3) // 2)
            if k_lo <= a_hi:
                for k in {k_lo, a_hi, (u + 2 * m - 4) // 4, (u + 2 * m - 4 + 3) // 4}:
                    if k_lo <= k <= a_hi:
                        best = max(
                            best,
                            c0
                            + (u - 1) * (m - u + 1)
                            + (m - 1)
                            + k * (u + 2 * m - 4)
                            - 2 * k * k,
                        )
    # clean = 2: pure 0..2, mixed m-pure, dirty u-2.
    if u >= 2:
        for pure in range(3):
            mixed = m - pure
            if mixed < 0:
                continue
            r_lo = max(u - 2, mixed)
            r_hi = min(defects, 2 * mixed, 2 * m - 2)
            for r in range(r_lo, r_hi + 1):
                d = r - mixed
                repeats = 2 * m - r - 2
                firsts = c0 + (r - u + 2) * (u - 1)
                # Candidate 1: low==0 boundary (pure 0/1) or low==1 (pure 2).
                b1 = min(u - 1, 2 * d + 3 if pure == 0 else 2 * d + 2)
                if b1 >= 1 and (pure < 2 or repeats >= 1):
                    best = max(
                        best, firsts + repeats * b1 - (1 if pure == 2 else 0)
                    )
                # Candidate 2: quadratic region for b.
                q_lo, q_hi = 2 * d + 3, min(u - 1, 2 * d + repeats - pure + 3)
                if q_lo <= q_hi:
                    k0 = firsts + (2 * d + 1) * (pure - 2 * d - 3)
                    bcoef = repeats + 4 * d - pure + 4
                    for b in {q_lo, q_hi, bcoef // 2, (bcoef + 1) // 2}:
                        if q_lo <= b <= q_hi:
                            best = max(best, k0 + bcoef * b - b * b)
    return min(best, f)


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


@cache
def _h2_tail(palette: tuple[int, ...]) -> int:
    """Price the height-two tail of a palette.

    Pure in the palette; cached because _profile_price calls it once
    per (h4, refs) grid point (round 18 profile: ~500k calls over 300
    palettes, ~40% of probe time, all repeats).
    """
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
