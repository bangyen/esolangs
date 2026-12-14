"""Worst-case order sweeps along a full Markont decision path."""

from collections import Counter
from functools import cache
from itertools import pairwise

from esolangs.languages.markont.interpreter import _Image


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Cap each sweep by the available targets and one reservation per node."""
    caps = level_caps(n)
    return {
        "C": sum(min(parents, children + 1) for parents, children in pairwise(caps))
    }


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


def _sweep_widths(widths: Counter[int]) -> list[int]:
    """Child name widths, widest first, for sweep pricing."""
    return sorted((w for w, k in widths.items() for _ in range(k)), reverse=True)


def _joint_pair_sweep(widths: Counter[int], probe: int) -> int:
    """Max pairs-plus-sweep for a single parent at a complete level.

    The parent's two children are distinct names from the pool (or one
    name beside constant zero). A child on the lo side costs 23+2w, on
    the hi side 11+w; the pair orders add 46+2*probe+w_l+w_r for two
    nonzero children, 34+2*probe+w for a nonzero zero-child beside zero,
    35+2*probe+w for a nonzero one-child beside zero. Equal children
    activate directly for 23+2w and sweep nothing.
    """
    ws = _sweep_widths(widths)
    best = 0
    for w in ws:
        best = max(
            best,
            57 + 2 * probe + 3 * w,  # nonzero zero-child beside zero
            46 + 2 * probe + 2 * w,  # nonzero one-child beside zero
            23 + 2 * w,  # equal children, direct activation
        )
    for i, high in enumerate(ws):
        for low in ws[i + 1 :]:
            best = max(best, 80 + 2 * probe + 3 * high + 2 * low)
    return best


def _doubling_sweep(start: int, nodes: int) -> int:
    """Sweep cost of a doubling level, by child position.

    The level's children are distinct, so each appears once in
    ids[d+1], in slot order, and takes rank start+j. The left child
    (even slot) rests on the lo side (23+2w) and the right child (odd
    slot) on the hi side (11+w). This is exact for the level, and an
    upper bound for any table at a caps-doubling level: the bound
    counts every slot once, while the table sweeps each distinct child
    once per side it occurs on, at its first-occurrence width, and
    every slot's width is at least its child's first-occurrence width.
    The old rule (P widest on lo) overcounted by 1 whenever the widths
    straddled a boundary with a wide name on an odd slot (n=7,8,10,11).
    """
    total = 0
    for j in range(nodes):
        w = name_width(start + j)
        total += 23 + 2 * w if j % 2 == 0 else 11 + w
    return total


def _transition_sweep(widths: Counter[int], parents: int) -> int:
    """Max sweep cost at a transition level, from the side assignment.

    A child name rests on the hi side (11+w), the lo side (23+2w), or
    both (34+3w). Each parent contributes one slot per side, so with C
    distinct children the side sets satisfy |B| + |L| <= P and
    |B| + |H| <= P with |B| + |L| + |H| = C; a both-name also needs an
    extra occurrence beyond its first, and the 2P slots hold C first
    occurrences, so |B| <= 2P - C. Widths sort desc into both, then lo,
    then hi (the side prices have slopes 3 > 2 > 1). When the repeat
    budget is at most one (2P - C <= 1), the scan order forces one of
    the three narrowest names into both or lo: the first-appearing
    halves are the narrowest, and a single repeat cannot keep all three
    off the lo side with the both-name wide. The cheapest repair is
    charged (moving a narrow name to lo loses the width gap; to both
    loses twice it). At n=6 the old price assumed the 8 widest names on
    both sides (320); the slot count allows only one both-name and the
    scan order forces a narrow name onto the lo side, so the true max
    is 316 and S(6) is 4234, not 4238.
    """
    ws = sorted((w for w, k in widths.items() for _ in range(k)), reverse=True)
    total = len(ws)
    extra = 2 * parents - total
    pref = [0]
    for w in ws:
        pref.append(pref[-1] + w)
    narrow = min(3, total)
    best = 0
    # The value for (both, lo) is 11*total + pref[total] + 23*both +
    # 12*lo + pref[both] + pref[both+lo], so for fixed both it is
    # strictly increasing in lo (widths are positive), and the
    # narrow-name penalty weakly decreases in lo. The max over lo is
    # therefore at the largest feasible lo, so the inner loop over lo
    # is replaced by that value directly. (At n=21 the big level has
    # extra ~= 65537, so the old double loop ran ~4e9 iterations and
    # never finished; this loop is O(total).)
    for both in range(0, min(total, parents, extra) + 1):
        lo = min(parents - both, total - both)
        hi = total - both - lo
        value = (
            34 * both
            + 3 * pref[both]
            + 23 * lo
            + 2 * (pref[both + lo] - pref[both])
            + 11 * hi
            + (pref[total] - pref[both + lo])
        )
        if extra <= 1 and hi >= narrow:
            # The narrowest names all sit in hi; move the smallest
            # one to lo (displacing lo's smallest) or to both
            # (displacing both's smallest), whichever loses less.
            smallest = ws[-1]
            penalty = None
            if lo:
                penalty = ws[both + lo - 1] - smallest
            if both:
                alt = 2 * (ws[both - 1] - smallest)
                penalty = alt if penalty is None else min(penalty, alt)
            if penalty is None:
                continue
            value -= penalty
        best = max(best, value)
    return best


@cache
def _size_bound(n: int) -> int:
    caps = level_caps(n)
    root = n + 2
    starts = [root]
    for parents in caps[:-1]:
        starts.append(starts[-1] + parents)
    leaf_rank = starts[-1]
    size = 56 + 3 * name_width(n + 1) + 2 * name_width(root)
    size += sum(count * (34 + 3 * w) for w, count in _width_counts(1, n).items())
    for d, (parents, nodes) in enumerate(pairwise(caps)):
        probe = name_width(d + 1)
        size += sum(
            count * (33 + 3 * w)
            for w, count in _width_counts(starts[d], parents).items()
        )
        widths = _width_counts(starts[d + 1], nodes)
        if nodes == 2 * parents:
            # Each edge introduces a distinct child.
            pairs = parents * (46 + 2 * probe) + sum(w * k for w, k in widths.items())
            # Each child is swept on exactly one side, and the side is
            # fixed by position: the left child (even slot) rests on lo,
            # the right child (odd slot) on hi; see _doubling_sweep.
            sweep = _doubling_sweep(starts[d + 1], nodes)
            size += pairs + 66 + 6 * probe + sweep
        else:
            leaf = name_width(leaf_rank)
            leaf_rank += 1
            widths[leaf] += 1
            size += 58 + 3 * leaf
            if parents == 1:
                # One parent: its pair type and its sweep side are the
                # same choice, so price them jointly (n=1: 62, not 75).
                size += _joint_pair_sweep(widths, probe) + 66 + 6 * probe
                continue
            prices = _pair_prices(widths, probe, leaf)
            # Every shorter name must occur. At the transition this and
            # the distinct-pair supply are jointly sharp (markont-size.md).
            deficit = sum((leaf - w) * k for w, k in widths.items())
            pairs = min(
                _priciest(prices, parents),
                parents * (46 + 2 * probe + 2 * leaf) - deficit,
            )
            # A both-name needs an extra occurrence beyond its first, so
            # the side assignment (not the P widest on both sides) prices
            # the sweep; see _transition_sweep.
            sweep = _transition_sweep(widths, parents)
            # Joint pairs+sweep ceiling: a pair costs at most
            # 46+2*probe+w_l+w_r, so pairs <= P*(46+2*probe) plus the slot
            # widths, and the sweep splits by side. On one side a child
            # present d times contributes d*w plus 23+2w (lo) or 11+w (hi)
            # once; the first occurrence is worth at least 23+3w (lo) or
            # 11+2w (hi) and later ones at most leaf, while a missing
            # child saves at least that much, so each side is at most
            # sum(23+3w) / sum(11+2w) plus leaf*(P-C). The separate
            # ceilings overcount when both are near-maximal at once: the
            # distinct deficit counts each short child once, but the sweep
            # maximum needs every child on both sides, i.e. twice
            # (n=12: joint 24159 vs separate 24285). Needs leaf <= 13 so
            # the missing-child saving beats the extra-slot gain.
            children = sum(widths.values())
            joint = (
                parents * (46 + 2 * probe)
                + sum((34 + 5 * w) * k for w, k in widths.items())
                + 2 * leaf * (parents - children)
            )
            size += min(pairs + sweep, joint) + 66 + 6 * probe
    return size


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return the exact worst-case Markont source size at arity ``n``.

    Through n=6 only the DAG ships (S = _size_bound). From n=7, _interval_parts
    races k in {2, 3}: k=2 peaks at (n+35)*2^(n-2)+1482 (all 14 nonconstant
    4-bit chunks, 2^(n-2) runs, all 1-char names), k=3 peaks at
    (n+35)*2^(n-3)+26164 (all 254 nonconstant 8-bit chunks, 14 1-char names
    used once, 2^(n-3)-14 2-char runs). At n=12 the two trade off over
    z in 0..30 zero-half chunks (-13 in k=2) and d in 0..14 diagonal chunks
    (-47 in k=2), peaking at 49092 (z=29, d=3: l2=49092, l3=49136).
    """
    if n <= 6:
        return {"S": _size_bound(n)}
    if n <= 11:
        return {"S": (n + 35) * (1 << (n - 2)) + 1482}
    if n == 12:
        return {"S": 49092}
    return {"S": min(_size_bound(n), (n + 35) * (1 << (n - 3)) + 26164)}
