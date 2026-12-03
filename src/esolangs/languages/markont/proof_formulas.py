"""Worst-case order sweeps along a full Markont decision path."""

from collections import Counter
from functools import cache
from itertools import pairwise

from esolangs.languages.markont.interpreter import _Image


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Maximum number of distinct nonzero children swept across all levels."""
    children = 0
    for depth in range(1, n + 1):
        bits = 1 << (n - depth)
        children += (1 << bits) - 1 if bits <= depth else 1 << depth
    return {"C": children}


def _width(value: int) -> int:
    return max(1, value.bit_length())


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price books, last trades and active blocks along each feasible path."""
    image = _Image(program.replace("$", "1"))
    blocks = image.blocks
    nodes = {symbol: i for i, (symbol, _, price, _) in enumerate(blocks) if price == 6}
    sweeps = {
        (symbol, low): i
        for i, (symbol, low, price, _) in enumerate(blocks)
        if price in (2, 8)
    }
    ranks = {
        block: {order[1]: j for j, (order, _) in enumerate(blocks[block][3][2:])}
        for (_, low), block in sweeps.items()
        if not low
    }
    cursors = [
        _width(i) + _width(max(j for j, (_, qty) in enumerate(orders) if qty)) + 1
        for i, (_, _, _, orders) in enumerate(blocks)
    ]
    active = sum(_width(i) for i, (_, low, _, _) in enumerate(blocks) if low)
    symbols = len(image.symbols)
    root = blocks[0][3][-1][0][1]
    # One bit per price, two empty market counts per book, two halt flags,
    # and two extra price bits per input set to 5. Init starts with every
    # input's bid at 9 present: five bits.
    fixed = 3 * symbols + 7 * n + 2
    if root not in nodes:
        one = bool(blocks[0][3][-1][1])
        return {"W": fixed + 2 * one + active + cursors[0]}

    # Root trades at 9 (+3 price bits). Each depth deactivates the parent
    # before raising its child; the input resets before the sweep trades.
    # Init's root trade transiently rests a five-bit bid.
    worst = 0
    pending: list[tuple[int | None, int, int, int, int, int]] = [
        (root, 0, 5, 0, active, cursors[0])
    ]
    while pending:
        symbol, balance, peak, zeros, active, cursor = pending.pop()
        if symbol is None:
            # Set every untested bit to one. Each tested zero omits its
            # five-bit bid from the initial book and every subsequent price.
            worst = max(worst, peak - 5 * zeros + active + cursor)
            continue
        block = nodes[symbol]
        orders = blocks[block][3]
        active = max(active, _width(block))
        cursor = max(cursor, cursors[block])
        peak = max(peak, balance + 2)  # Reset trades at 0, or leaf output at 1.
        (_, tail, price), _ = orders[-1]
        if price == 0:
            pending.append((None, balance, peak, zeros, active, cursor))
        elif price == 9:
            pending.append(
                (tail, balance, max(peak, balance + 5), zeros, active, cursor)
            )
        else:
            # The probe is the closing SELL and BUY at 1 on the input.
            children = {buy: child for (buy, child, _), _ in orders[2:-2]}
            high, low = children.get(False), children.get(True)
            balance += 5 * (high is not None) + 4 * (low is not None)
            peak = max(peak, balance)
            for low_bit, target in ((False, high), (True, low)):
                sweep = sweeps[tail, low_bit]
                # The probe's SELL takes the bid at 9 and its BUY rests a
                # two-bit bid at 1, or the SELL rests at 1 and the BUY takes
                # it. Then the reset transiently bids at 5.
                start = balance - (0 if low_bit else 3)
                top = max(peak, start + 4, balance + 2 * low_bit)
                if low_bit:
                    # A match replaces bid 7 by bid 1. Other SELL/BUY pairs
                    # cost two transient bits, already covered by the reset.
                    end = start - 2 * (target is not None)
                else:
                    # Each unmatched BUY rests five bits. Only the target
                    # removes a reserved SELL: peak just before it or at end.
                    sequence = ranks[sweep]
                    before = len(sequence) if target is None else sequence[target]
                    end = start + 5 * len(sequence) - 10 * (target is not None)
                    top = max(top, start + 5 * before, end)
                pending.append(
                    (
                        target,
                        end,
                        top,
                        zeros + low_bit,
                        max(active, _width(sweep)),
                        max(cursor, cursors[sweep]),
                    )
                )
    return {"W": fixed + 3 + worst}


def level_caps(n: int) -> list[int]:
    """Cap nonconstant nodes by both row positions and distinct masks."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        places = 1 << (n - height)
        caps.append(min(places, masks - 2))
        masks = min(masks * masks, places + 2)
    return [*reversed(caps), 0]


def _width_counts(first: int, count: int) -> Counter[int]:
    """Count name widths in a consecutive interval of one-based ranks."""
    widths: Counter[int] = Counter()
    end = size = 25
    length = 1
    while count:
        if first <= end:
            used = min(count, end - first + 1)
            widths[length] = used
            first += used
            count -= used
        size *= 25
        end += size
        length += 1
    return widths


def name_width(rank: int) -> int:
    """Number of letters in the name assigned at this rank."""
    return next(iter(_width_counts(rank, 1)))


def _priciest(prices: Counter[int], count: int) -> int:
    total = 0
    for price in sorted(prices, reverse=True):
        take = min(count, prices[price])
        total += take * price
        count -= take
        if not count:
            break
    return total


def _pair_prices(widths: Counter[int], probe: int, leaf: int) -> Counter[int]:
    prices: Counter[int] = Counter()
    for left, count in widths.items():
        # An unequal pair probes with SELL then BUY at 1: 11 + probe each.
        prices[35 + 2 * probe + left] += count  # zero, child
        prices[34 + 2 * probe + left] += count  # child, zero
        prices[23 + 2 * left] += count - int(left == leaf)  # equal internal children
        for right, other in widths.items():
            prices[46 + 2 * probe + left + right] += count * (
                other - int(left == right)
            )
    return prices


@cache
def _size_bound(n: int) -> int:
    caps = level_caps(n)
    root = n + 2
    starts = [root]
    for parents in caps[:-1]:
        starts.append(starts[-1] + parents)
    last = name_width(root + sum(min(2 * p, c + 1) for p, c in pairwise(caps)))

    def layer(
        d: int, parents: int, nodes: int, *, leaf: bool, relaxed: bool = False
    ) -> int:
        if not parents:
            return 0 if not nodes and not leaf else -1
        children = nodes + leaf
        if not children or (children > 2 * parents and not relaxed):
            return -1
        if parents > children * (children - 1) + 2 * children + nodes:
            return -1
        x = name_width(d + 1)
        widths = _width_counts(starts[d + 1], nodes)
        if leaf:
            widths[last] += 1
        pairs = _priciest(_pair_prices(widths, x, last if leaf else 0), parents)
        if not relaxed:
            # Give every child the widest name, then deduct at least one
            # occurrence per shorter child: each reachable name is referenced.
            wide = max(widths)
            uniform = _pair_prices(Counter({wide: children}), x, wide if leaf else 0)
            deficit = sum(count * (wide - width) for width, count in widths.items())
            pairs = min(pairs, _priciest(uniform, parents) - deficit)
        own = sum(
            count * (33 + 3 * w)
            for w, count in _width_counts(starts[d], parents).items()
        )
        sweeps = 66 + 6 * x + sum(count * (34 + 3 * w) for w, count in widths.items())
        return own + pairs + sweeps + leaf * (58 + 3 * last)

    setup = 56 + 3 * name_width(n + 1) + 2 * name_width(root)
    setup += sum(count * (34 + 3 * w) for w, count in _width_counts(1, n).items())
    upper = sum(
        layer(d, p, c, leaf=True, relaxed=True)
        for d, (p, c) in enumerate(pairwise(caps))
    )
    # A feasible path in the profile maximization supplies its lower bound.
    # Each missing parent loses at least 36 chars of body and one distinct
    # pair of at least 25 chars. All other terms fit their relaxed layers.
    saturated = sum(
        layer(d, p, c, leaf=c < 2 * p) for d, (p, c) in enumerate(pairwise(caps))
    )
    missing = (upper - saturated) // 61
    # Every missing child position propagates down a doubling level.
    # Work backward from the last level: two edges per remaining parent
    # must cover at least the next level's minimum node count.
    floors = [0] * len(caps)
    for d in reversed(range(n)):
        floors[d] = max(caps[d] - missing, (floors[d + 1] + 1) // 2)
    if n > 22:
        for d, (p, c) in enumerate(pairwise(caps)):
            if floors[d] == p and floors[d + 1] == c and c == 2 * p:
                upper -= layer(d, p, c, leaf=True, relaxed=True) - layer(
                    d, p, c, leaf=False
                )
        return setup + upper
    scores = {1: 0}
    for d, cap in enumerate(caps[1:]):
        following: dict[int, int] = {}
        for parents, score in scores.items():
            for nodes in range(floors[d + 1], min(2 * parents, cap) + 1):
                price = max(
                    layer(d, parents, nodes, leaf=leaf) for leaf in (False, True)
                )
                if price >= 0:
                    following[nodes] = max(following.get(nodes, 0), score + price)
        scores = following
    return setup + scores[0]


def size_terms(n: int, _: str) -> dict[str, int]:
    """Price the heaviest distinct parent pairs and their reachable children."""
    return {"S": _size_bound(n)}
