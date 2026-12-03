"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from bisect import bisect_left, bisect_right
from collections import Counter
from functools import cache
from itertools import accumulate, pairwise
from math import lcm

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.stackflow.interpreter import _flat, _Image


def _width(symbol: int) -> int:
    return max(1, symbol.bit_length())


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Maximize each unconsumed input independently above the chosen path."""
    zero, one = (_Image(program.replace(TEMPLATE_CHAR, bit)) for bit in "01")
    initial = sum(
        max(_width(a), _width(b))
        for left, right in zip(zero.initial, one.initial, strict=True)
        for a, b in zip(_flat(left), _flat(right), strict=True)
    )

    @cache
    def peak(stack: int, symbol: int) -> int:
        pushes, read = zero.rules[stack][symbol]
        if len(pushes) != 2 or read is None:
            return 0  # The leaf pops its symbol and writes directly to output.
        # Neither child is a floor: its rule continues, and a proper
        # subtable cannot push its own name back. Both children survive
        # through the input pop; the unused sibling stays on its stack.
        gain = sum(_width(child) for _, child in pushes) - _width(symbol)
        input_width = max(_width(zero.names[read].index(bit)) for bit in "01")
        future = max(peak(s, child) for s, child in pushes)
        return max(0, gain + max(0, future - input_width))

    root = _flat(zero.initial[0])[0]
    # The highest input stack is read first. A separate halt stack, when
    # present, is higher and every leaf targets it. Thus every path visits
    # the widest pop target, even if it reaches a leaf early.
    pointer = max(
        _width(target)
        for rules in zero.rules
        for _, target in rules
        if target is not None
    )
    return {"W": initial + peak(0, root) + pointer}


def level_caps(n: int) -> list[int]:
    """Maximum nonconstant subtables by height, smallest first."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        places = 1 << (n - height)
        caps.append(min(places, masks - 2))
        masks = min(masks * masks, places + 2)
    return caps


def _mentions(pairs: int, children: int) -> int:
    """Maximum internal child mentions among distinct ordered pairs."""
    both = min(pairs, children * children)
    return 2 * both + min(pairs - both, 4 * children)


def _rule_size(caps: list[int], split: int = -1, least: int = 0) -> int:
    n = len(caps)
    copies = [2 * min(c, p) for c, p in pairwise(caps)] + [1]
    rules = sum(r * (42 + len(str(h + 2))) for h, r in enumerate(copies, 1))
    frequencies: Counter[int] = Counter()
    for h, nodes in enumerate(caps):
        incoming = 1  # initial root
        if h + 1 < n:
            parents = copies[h + 1]
            # Two copies per pair; C² pairs spell two internal children,
            # 4C pairs spell one (either bit leaf on either side).
            both = min(parents, 2 * nodes * nodes)
            incoming = 2 * both + min(parents - both, 8 * nodes)
            if h + 1 == split:
                # Each distinct parent has one first copy and at most one
                # repeat. Marginal child mentions decrease from 2 to 1 to 0.
                incoming = _mentions(least, nodes) + _mentions(parents - least, nodes)
        # Pad to the level cap, then balance the spelling counts. Moving
        # one use from a common name to a rarer one can only raise the
        # minimum naming cost, even when names from all levels compete.
        slots = 1 << (n - h - 1)
        if h + 1 < n:
            # Giving each name two definitions and every distinct parent
            # two copies makes all padded frequencies even. Each pair
            # then contributes once per copy to each internal child.
            slots = min(slots, nodes + _mentions(caps[h + 1], nodes))
        if copies[h] + incoming >= 2 * slots:
            # Both bounds balance integer counts before doubling.
            count, extra = divmod(slots, nodes)
            frequencies[2 * count] += nodes - extra
            frequencies[2 * count + 2] += extra
            continue
        count, extra = divmod(copies[h] + incoming, nodes)
        frequencies[count] += nodes - extra
        frequencies[count + 1] += extra
    width, left, capacity = 1, 88, 88
    for count in sorted(frequencies, reverse=True):
        names = frequencies[count]
        while names:
            take = min(left, names)
            rules += take * count * (min(width, 63) - 1)
            names -= take
            left -= take
            if not left:
                width += 1
                capacity *= 88
                left = capacity
    return rules


def _decimal_sum(last: int) -> int:
    """Total decimal digits from one through last."""
    total = 0
    threshold = 1
    while threshold <= last:
        total += last - threshold + 1
        threshold *= 10
    return total


def size_terms(n: int, _: str) -> dict[str, int]:
    """Bound copies and child mentions jointly where internal pairs run out."""
    # The finite-name estimate first beats the diagram estimate at 416.
    # Reading an essential input requires at least one named node.
    if n >= 416:
        supply: int = sum(88**width for width in range(1, 64))
        extra: int = sum((width - 1) * 88**width for width in range(1, 64))
        tail = 10**40 - 3
        reads = (supply + tail + 1) // 2
        # Within six reads of the peak the clipped witness loses at most
        # 18 characters, inside the 20-character exclusion margin.
        used = min(reads, max(n, reads - 6))
        ceiling = _tail_maximum(n, supply, extra, used, 2 * used - supply - 1)
        if n >= reads - 6:
            return {"S": ceiling}
        # Padding to the first exact arity adds at least four per input.
        return {
            "S": min(
                ceiling,
                _finite_ceiling(n, supply, extra),
                _level_price_ceiling(n, supply),
            )
        }
    caps = level_caps(n)
    if n == 415:
        # Only the nine-input level overflows. Reversed pairs compressed
        # into double definitions attain this clipped price (StackFlow proof).
        caps[8] -= sum(caps) - sum(88**width for width in range(1, 64))
    rules = _rule_size(caps)
    for h in range(1, n - 1):
        cap, half = caps[h], caps[h + 1]
        if cap <= max(half, caps[h - 1] ** 2):
            continue
        # At most 2*half copies. Counts below half fit the first band
        # starting at half by padding both sets of distinct pairs.
        # In [lo, hi], hi bounds the number of names; lo maximizes the
        # mentions from first and repeat copies by concavity of _mentions.
        hi, span, worst = cap, 1, 0
        while hi >= half:
            lo = max(half, hi - span + 1)
            caps[h] = hi
            worst = max(worst, _rule_size(caps, h, lo))
            hi = lo - 1
            span *= 2
        rules = min(rules, worst)
        break
    # Four fixed stacks (63, 59, 59, 71 chars), n input stacks (85),
    # n slots, separators, and two occurrences of each heading number.
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = (2 if n == 1 else 4) * (26 + len(str(n + 4)) + len(str(n + 3)))
    return {"S": fixed + leaves + rules}


def _required_width(reads: int, supply: int) -> int:
    """Least peak width consistent with the root and subtable capacities."""
    levels, names = reads, supply
    top, masks = 1, 4
    # Removing a narrow level raises the remaining average. Either end
    # can become binding again, so always peel the narrower one first.
    while min(top, masks - 2) * levels < names:
        levels -= 1
        if top <= masks - 2:
            names -= top
            top *= 2
        else:
            names -= masks - 2
            masks *= masks
    return -(-names // levels)


def _level_price_ceiling(n: int, supply: int) -> int:
    """Price the unrestricted diagram and the first wide level separately."""
    width = _required_width(min(n, supply), supply)
    base = _level_group_bound(n, supply, width, reserve_peak=False)
    assert base is not None
    peak = _level_group_bound(n, supply, width, reserve_peak=True)
    return base if peak is None else min(base, peak)


def _group_prices(
    pool: list[int], ends: list[int], width: int, *, reserve_peak: bool
) -> tuple[list[int], int, int, int]:
    """Return scaled group prices, their intercept and the excess peak charge."""
    scale = lcm(*(b - a for a, b in pairwise(ends)))
    means = []
    for a, b in pairwise(ends):
        excess = sum(b - max(a, threshold) for threshold in pool if threshold < b)
        means.append(excess * (scale // (b - a)))
    intercept = debt = 0
    if reserve_peak and len(ends) > 3:
        # Price the last partial cycle of integer mentions at its own mean.
        count = ends[1]
        cycles, rest = divmod(2 * count + 4 * width, count)
        if rest:
            scale *= rest
            means = [v * rest for v in means]
            partial = sum(max(0, rest - threshold) for threshold in pool) * (
                scale // rest
            )
            intercept = cycles * count * (means[0] - partial)
            debt = 4 * (bisect_left(pool, count) * scale - partial)
            means[0] = partial
    if reserve_peak:
        means[:-2] = reversed(means[:-2])
    return means, scale, intercept, debt


def _level_group_bound(
    n: int, supply: int, width: int, *, reserve_peak: bool
) -> int | None:
    """Charge each name once across the nested level-width thresholds."""
    reads = min(n, supply)
    # Reserve widths bottom-up and permute names within each group.
    # Its mean width bounds optimal spelling however uses are distributed.
    pool: list[int] = list(accumulate(88**width for width in range(1, 64)))
    masks, cap = 4, []
    while masks - 2 < supply:
        cap.append(masks - 2)
        masks *= masks
    ends = [0, *(v for v in accumulate(cap) if v < supply), supply]
    if reserve_peak:
        longest = bisect_left(pool, supply)
        end = ends[-2] + width
        if longest == 0 or not pool[longest - 1] <= end < supply:
            return None
        # The last mask layer supplies many more child mentions than the
        # small layers. Reserve its short names first, still below the peak.
        sizes = [b - a for a, b in pairwise(ends[:-1])]
        ends = [0, *accumulate(reversed(sizes)), end, supply]
    means, scale, intercept, debt = _group_prices(
        pool, ends, width, reserve_peak=reserve_peak
    )
    edges = []
    child_extra = 0
    for height, extra in enumerate(means, 1):
        edges.append(
            2 * ((42 + len(str(height + 2))) * scale + extra + 2 * child_extra)
        )
        child_extra = extra
    upper_extra = means[-1]
    starts = list(range(1, len(edges) + 1))
    height = len(edges) + 1
    while height <= reads:
        starts.append(height)
        digits = len(str(height + 2))
        edges.append(2 * ((42 + digits) * scale + 3 * upper_extra))
        height = 10**digits - 2

    def prefix_sum(prices: list[int], end: int, sums: list[int]) -> int:
        if not end:
            return 0
        band = bisect_right(starts, end) - 1
        return sums[band] + (end - starts[band] + 1) * prices[band]

    def subtotals(prices: list[int]) -> list[int]:
        return [
            0,
            *accumulate(
                (b - a) * price
                for (a, b), price in zip(pairwise(starts), prices[:-1], strict=True)
            ),
        ]

    # At width j the nonempty levels lie between the mask limit at the
    # bottom and the binary branching limit at the top (heights start at 1).
    low = bisect_left(cap, width) + 1
    high = reads - (width - 1).bit_length()
    bands = sorted(
        (
            (edge, min(high, right) - max(low, left))
            for edge, left, right in zip(
                edges, starts, [*starts[1:], reads + 1], strict=True
            )
            if min(high, right) > max(low, left)
        ),
        reverse=True,
    )

    def cutoff(loss: int) -> tuple[int, int]:
        # At the peak, lambda - sum(max(edge-lambda, 0)) must cover loss.
        # Start with the extra vertex and include each dearer edge band.
        charge, span = loss, 1
        for edge, length in bands:
            if edge * span <= charge:
                break
            charge += edge * length
            span += length
        return charge, span

    def threshold_score(charge: int, span: int, *, forced: bool) -> int:
        positive = [max(0, span * edge - charge) for edge in edges]
        sums = subtotals(positive)
        score = charge * supply
        previous = 0
        stops = {supply, width, *cap, *(1 << i for i in range(supply.bit_length()))}
        for count in cap:
            if count * count < supply:
                stops.update((count * count, min(supply, count * count + 4 * count)))
        for stop in sorted(stops):
            first = bisect_left(cap, stop) + 1
            last = reads - (stop - 1).bit_length()
            if last < first:
                break
            gain = prefix_sum(positive, last - 1, sums) - prefix_sum(
                positive, first - 1, sums
            )
            if first < last and first > 1:
                children = cap[first - 2]
                both = children * children
                leaves = int(stop > both) + int(stop > both + 4 * children)
                band = bisect_right(starts, first) - 1
                discount = 2 * leaves * means[min(first - 2, len(means) - 1)] * span
                gain -= min(positive[band], discount)
            residual = gain - charge
            # Through a known peak at least one occupied run pays the
            # extra vertex, even when the resulting surplus is negative.
            if not forced or stop > width:
                residual = max(0, residual)
            score += (stop - previous) * residual
            previous = stop
        return score // span

    score = threshold_score(*cutoff(0), forced=False)
    if reserve_peak:
        cost = (upper_extra - means[-2]) * (6 * supply + 1) + debt * width
        score = max(score, threshold_score(*cutoff(-(-cost // width)), forced=True))
    fixed = 252 + 4 * n + 85 * reads + 2 * (reads + 3)
    fixed += 2 * (_decimal_sum(reads + 4) - reads - 4)
    fixed += 4 * (26 + 2 * len(str(reads + 4)))
    return fixed + (intercept + upper_extra + edges[-1] // 2 + score) // scale


def _finite_ceiling(n: int, supply: int, extra: int) -> int:
    """Relaxed price used to exclude sparse diagrams in the eventual proof."""
    reads = min(n, supply)
    digits = len(str(reads + 4))

    # Growing from p parents to c children forces at least 2(c-p)
    # single definitions: c+d <= 2p for d doubly defined children.
    # Sum to the widest level and count the single root. Each unused
    # name can lower the required width by at most one in this bound.
    width = _required_width(reads, supply)
    copy_limit = min(2 * supply - 3, 2 * (supply - width) + 1)

    def price(k: int, *, four_rules: bool, limit: int = 2 * supply) -> int:
        # The root and the first two names below it each lack a copy
        # (or follow the single child until the first fork). Each double
        # needs a left edge from a multi-node level. Its last such level
        # has at most one double below it, wasting at least one edge.
        # A chain, including a diagram of fewer than three nodes, fits S.
        copies = max(supply, min(copy_limit, 3 * supply - 2 * k - 1))
        copies = min(copies, limit)
        # Most frequent names receive the shortest widths. Their mean
        # extra width per mention is at most the unweighted pool mean.
        spelling = (3 * copies + 1) * extra // supply
        # Each essential level spells its own read stack at least once.
        discount = k * digits - _decimal_sum(k + 2) + 2
        if four_rules:
            # At most U = 2*M - copies names lack a second copy. Each
            # singleton level except the last forces one such name below
            # it; the root supplies the last charge. Thus the total
            # shortfall below four rules per level is at most 3*U:
            # two per singleton level, plus one per missing copy.
            # Clip digit savings at 61 per missing rule; shorter stack
            # numbers can lose at most four further discounts apiece.
            cutoff = digits - 61
            last = min(k + 2, 10 ** (cutoff - 1) - 1)
            short = (last - 2) * cutoff - _decimal_sum(last) + 2
            discount = 4 * (discount - short) - 183 * (2 * supply - copies)
        rules = copies * (42 + digits) - discount
        headings = 2 * (_decimal_sum(k + 4) - k - 4)
        return rules + spelling + 85 * k + 2 * (k + 3) + headings

    # Before rounding the spelling cost, each side of the copy-count
    # breakpoint is convex (decimal sums have nondecreasing increments).
    # Taking the floor preserves the endpoint upper bound.
    middle = (3 * supply - 1 - copy_limit) // 2
    fixed = 252 + 4 * n + 4 * (26 + 2 * digits)
    endpoints = (0, min(reads, middle), min(reads, middle + 1), reads)
    ceiling = max(price(k, four_rules=False) for k in endpoints)
    if digits >= 64:
        # Clipping replaces each read width by max(width, cutoff),
        # still nondecreasing. The price also still increases in copies:
        # the pool mean adds over 180 characters per three mentions.
        ceiling = min(ceiling, max(price(k, four_rules=True) for k in endpoints))
    if reads == supply:
        # Split at a rule count high enough for missing mentions to fit
        # in the width-63 band. The smaller-count price changes slope
        # where the declining copy ceiling crosses this limit.
        limit = 2 * supply - supply // 8
        cross = (3 * supply - 1 - limit) // 2
        sparse = max(
            price(k, four_rules=True, limit=limit) for k in (0, cross, cross + 1, reads)
        )
        dense = max(_dense_price(k, supply, extra) for k in endpoints)
        ceiling = min(ceiling, max(sparse, dense))
    return fixed + ceiling


def _dense_price(k: int, supply: int, extra: int) -> int:
    """Price the full-supply regime when fewer than supply/8 copies are missing."""
    copies = min(2 * supply - 3, 3 * supply - 2 * k - 1)
    missing = 2 * supply - copies
    # For L singleton levels and U singly defined names, each singleton
    # parent contributes one single child, or two when it forks. Count
    # the root separately. A nonforking singleton spells a leaf, and a
    # terminal singleton spells two. Thus leaf mentions >= 2L-U+1.
    # Pad to supply names and balance frequencies. Six uses per name cost
    # 6*extra. Removing scarce uses deducts 62 each: at most 4*missing
    # need be removed in this bound, fewer than the 88**63 longest names.
    spelling = 6 * extra + 62 * (3 * copies - 6 * supply)
    # Clip the decimal discount at 82.5 digits. At most 2L+U rule
    # slots are missing and at most three per level. Combining their
    # cost with the leaf discount leaves at most (3*82.5-62)*U.
    # This clip balances two rule losses against one extra input stack.
    last = min(k + 2, 10**40 - 1)
    twice_short = 81 * (last - 2) - 2 * _decimal_sum(last) + 4
    read_discount = 123 * k - _decimal_sum(k + 2) + 2
    rules = 165 * copies + spelling - 4 * read_discount
    rules += (3 * twice_short + 371 * missing) // 2
    headings = 2 * (_decimal_sum(k + 4) - k - 4)
    return rules + 85 * k + 2 * (k + 3) + headings


def _tail_maximum(n: int, supply: int, extra: int, reads: int, tail: int) -> int:
    """Size of the full-name witness with a singleton root and odd tail."""
    copies = 3 * supply - 2 * reads - 1
    stacks = 252 + 4 * n + 85 * reads + 2 * (_decimal_sum(reads + 4) - 1)
    leaves = 4 * (26 + 246)
    read_digits = 4 * (_decimal_sum(reads + 2) - 2) - 3 * (_decimal_sum(tail + 1) - 2)
    read_digits -= 2 * len(str(tail + 2)) + 5 * 123
    names = 6 * extra - 62 * (4 * tail + 11)
    return stacks + leaves + 42 * copies + read_digits + names
