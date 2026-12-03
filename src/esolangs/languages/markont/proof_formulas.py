"""Worst-case order sweeps along a full Markont decision path."""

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
    # input BUY present: one bid at 1 and one at 9 cost seven bits.
    fixed = 3 * symbols + 9 * n + 2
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
            children = {buy: child for (buy, child, _), _ in orders[2:-1]}
            high, low = children.get(False), children.get(True)
            balance += 5 * (high is not None) + 4 * (low is not None)
            peak = max(peak, balance)
            for low_bit, target in ((False, high), (True, low)):
                sweep = sweeps[tail, low_bit]
                start = balance - (2 if low_bit else 5)
                # The probe took a bid, then the reset transiently bids at 5.
                top = max(peak, start + 4)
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


def _levels(n: int) -> list[int]:
    caps = []
    masks = 4
    for height in range(1, n + 1):
        places = 1 << (n - height)
        caps.append(min(places, masks - 2))
        masks = min(masks * masks, places + 2)
    return [*reversed(caps), 0]


def small_profile(n: int) -> tuple[int, tuple[tuple[int, int], ...]]:
    """Price the reachable nonconstant-node counts and early one leaves."""
    caps = _levels(n)

    @cache
    def below(d: int, parents: int) -> tuple[int, tuple[tuple[int, int], ...]]:
        if not parents:
            return 0, ()
        best: tuple[int, tuple[tuple[int, int], ...]] = (0, ())
        for nodes in range(min(caps[d + 1], 2 * parents) + 1):
            for leaf in (0, 1):
                children = nodes + leaf
                pairs = children * (children - 1)
                if (
                    not children
                    or children > 2 * parents
                    or parents > pairs + 2 * children + nodes
                ):
                    continue
                # Two different nonzero children cost 38, zero then nonzero
                # costs 26, and a nonzero then zero or equal children cost 25.
                both = min(parents, pairs)
                sell = min(parents - both, children)
                layer = 61 * parents + 13 * both + sell + 72 + 37 * children + 61 * leaf
                tail, path = below(d + 1, nodes)
                best = max(best, (layer + tail, ((nodes, leaf), *path)))
        return best

    cost, profile = below(0, 1)
    return 61 + 49 * n + cost, profile


def _letters(rank: int) -> int:
    length = 1
    end = size = 25
    while rank > end:
        length += 1
        size *= 25
        end += size
    return length


def size_terms(n: int, _: str) -> dict[str, int]:
    """Bound node bodies and child sweeps by distinct subtables and name widths."""
    # At five inputs the six setup names and the root leave 18 letters.
    # The five child levels can use at most 2+4+8+3+1 distinct nonzero names.
    if n <= 5:
        return {"S": small_profile(n)[0]}
    caps = _levels(n)
    root = n + 2
    children_by_level = [
        min(2 * parents, child_nodes + 1) for parents, child_nodes in pairwise(caps)
    ]
    last = _letters(root + sum(children_by_level))
    total = 56 + 3 * _letters(n + 1) + 2 * _letters(root)
    total += sum(45 + 4 * _letters(i) for i in range(1, n + 1))
    next_name = root
    for depth, parents in enumerate(caps[:-1]):
        me = _letters(next_name + parents - 1)
        x = _letters(depth + 1)
        next_name += parents
        children = children_by_level[depth]
        both = min(parents, children * (children - 1))
        # Only unequal nonzero pairs place both pending orders. An equal
        # pair trades its child twice and never probes this input.
        single = max(24 + last + x, 23 + 2 * last)
        total += parents * (33 + 3 * me)
        total += both * (35 + 2 * last + x) + (parents - both) * single
        total += 66 + 6 * x + children * (34 + 3 * last) + 58 + 3 * last
    return {"S": total}
