"""Worst-case resources of both Markont routes: decision diagram and intervals."""

from collections import Counter
from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from math import comb

from esolangs.generation.projection import essential_inputs
from esolangs.languages.markont.generator import _interval_parts, _parts, markont
from esolangs.languages.markont.interpreter import _Block, _Image


def sweep_cap(n: int) -> int:
    """Cap each sweep by the available targets and one reservation per node."""
    caps = level_caps(n)
    return sum(min(parents, children + 1) for parents, children in pairwise(caps))


@dataclass(frozen=True)
class _Intervals:
    """An interval program's blocks, by role, as program indices."""

    init: _Block
    pa: int  # index of the init order bidding the top-span price
    pc: int  # index of the init order bidding the tail-span price
    chunks: dict[int, int]  # chunk symbol -> block
    runs: list[int]  # dispatch blocks on the top span, ascending threshold
    columns: list[int]  # dispatch blocks on the tail span, ascending threshold
    columns_of: dict[int, int]  # column symbol -> block


def _intervals(image: _Image) -> _Intervals | None:
    """Split an interval program into roles; None for a decision diagram."""
    blocks, init = image.blocks, image.blocks[0][3]
    if len(init) < 3 or image.symbols[init[2][0][1]] != "O":
        return None
    pa, pc = (i for i, ((_, _, p), _) in enumerate(init) if p is not None and p > 9)
    a, b = init[pa][0][1], init[pc][0][1]
    chunks = {
        blk[0]: i
        for i, blk in enumerate(blocks)
        if i
        and len(blk[3]) >= 3
        and blk[3][-1][0][1] == a
        and blk[3][-2][0][1] == blk[0]
    }

    def ascending(symbol: int) -> list[int]:
        found = [i for i, blk in enumerate(blocks) if i and blk[0] == symbol]
        return sorted(found, key=lambda i: blocks[i][2])

    columns_of = {
        blk[0]: i
        for i, blk in enumerate(blocks)
        if len(blk[3]) == 2 and image.symbols[blk[3][0][0][1]] == "O"
    }
    return _Intervals(blocks[0], pa, pc, chunks, ascending(a), ascending(b), columns_of)


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Steps of the decision diagram's sweeps, or of the interval dispatch.

    An interval program spends one choice and nine fixed init orders, two
    resting orders per chunk symbol, one per column and one per ignored
    input (count 1), then one path and two halting steps.  A run block is a
    choice and one order per chunk (or slot) it activates; a chunk block a
    choice, p bids and two resets; the column dispatch and the column block a
    choice and two orders each.  So a path costs 7+4a+P through a run
    activating a blocks with P bids in all and a set bit, 9 through the
    all-ones chunk, 5 through a zero run, 3 below the first run.
    """
    image = _Image(program.replace("$", "1"))
    shape = _intervals(image)
    if shape is None:
        return {"E": _diagram_steps(image)}
    # Init's orders: nine fixed, two per chunk, one per column, one per
    # ignored input.
    blocks, symbols = image.blocks, image.symbols
    paths = [3]
    for run in shape.runs:
        orders = blocks[run][3]
        if not orders[0][0][0]:
            paths.append(5)
            continue
        bodies = [blocks[shape.chunks[o[1]]][3][:-2] for o, _ in orders]
        if symbols[bodies[0][0][0][1]] == "O":
            paths.append(9)
            continue
        paths.append(7 + 4 * len(bodies) + sum(map(len, bodies)))
    return {"E": 3 + len(shape.init[3]) + max(paths)}


def _diagram_steps(image: _Image) -> int:
    """Init, the dearest path of nodes and sweeps, and two halting steps.

    A block costs one choice and its orders' quantities.  A node with equal
    children trades its child; any other trades its input, whose sweep trades
    the child of that bit, and a 0 bit's own init order places nothing.  A
    node tests its own input, so every path runs.
    """
    blocks = image.blocks
    cost = [1 + sum(count for _, count in orders) for _, _, _, orders in blocks]
    nodes = {symbol: i for i, (symbol, _, price, _) in enumerate(blocks) if price == 6}
    sweeps = {
        (symbol, low): i
        for i, (symbol, low, price, _) in enumerate(blocks)
        if price in (2, 8)
    }

    @cache
    def below(symbol: int | None) -> int:
        if symbol not in nodes:
            return 0
        block = nodes[symbol]
        orders = blocks[block][3]
        (_, tail, price), _ = orders[-1]
        if price == 0:
            return cost[block]
        if price == 9:
            return cost[block] + below(tail)
        children = {buy: child for (buy, child, _), _ in orders[2:-2]}
        return cost[block] + max(
            cost[sweeps[tail, low]] + below(children.get(low)) - low
            for low in (False, True)
        )

    return cost[0] + below(blocks[0][3][-1][0][1]) + 2


def _width(value: int) -> int:
    return max(1, value.bit_length())


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Peak order-book, price and control bits over every input row."""
    image = _Image(program.replace("$", "1"))
    shape = _intervals(image)
    if shape is None:
        return {"W": _diagram_workspace(n, image)}
    return {"W": _interval_workspace(image, shape)}


def _interval_workspace(image: _Image, shape: _Intervals) -> int:
    """Sum each written component's peak on the worst (run, column) pair.

    Every price is one bit except the two span prices, int("1"+bits) of the
    row's span inputs, held together from init until the chosen chunk
    resets the top one.  A resting entry costs its price's and count's
    widths; each book also holds two one-bit market counts.  The book peaks
    at the end of init (or as a span bid rests during init), or in the
    chunk block after its p bids and before its two resets.  The active set
    peaks with every run and column at or below the row's prices plus the
    chunk block, or with the columns plus the column block.  The pc peaks
    at init's last order, a chunk block's last order, or a column block.
    Halted and printed are one bit each.
    """
    blocks, symbols = image.blocks, image.symbols
    init = shape.init[3]
    ignored = [i for i, ((_, s, p), _) in enumerate(init) if s == 0 and p == 0]

    def bid(count: int) -> int:
        return 1 + _width(count) if count else 0

    def before(at: int) -> int:
        return bid(sum(i < at for i in ignored))

    books = 2 * len(symbols)
    end_init = (
        books + 6 + 4 * len(shape.chunks) + 2 * len(shape.columns) + bid(len(ignored))
    )
    top = len(str(init[shape.pa][0][2])) - 1
    tail = len(str(init[shape.pc][0][2])) - 1

    def largest(threshold: int | None, width: int) -> int:
        """The largest span price below the next threshold."""
        if threshold is None:
            return int("1" * (width + 1))
        return int("1" + f"{int(str(threshold + 1)[1:], 2) - 1:0{width}b}")

    worst = 0
    run_bits = 0
    for j, run in enumerate(shape.runs):
        run_bits += _width(run)
        nxt = shape.runs[j + 1] if j + 1 < len(shape.runs) else None
        pa = largest(None if nxt is None else blocks[nxt][2], top)
        orders = blocks[run][3]
        # The run activates its chunk blocks at once; they run in program order.
        chunks = (
            sorted(shape.chunks[o[1]] for o, _ in orders) if orders[0][0][0] else []
        )
        bodies = [blocks[c][3][:-2] for c in chunks]
        sets = {o[1] for body in bodies for o, _ in body if symbols[o[1]] != "O"}
        # Book after each chunk block's bids: the run crossed one resting
        # SELL per chunk; a block's resets drop its own BUY at 0 and A's, and
        # once A's is gone the i-th later reset joins one resting SELL at 0
        # on A, count i.  A column without a bid then rests its SELL too:
        # past the peak only when a later block left an A reset resting.
        held, peak = -2 * len(chunks), None
        for i, body in enumerate(bodies):
            bids = 2 * sum(symbols[o[1]] != "O" for o, _ in body)
            peak = max(held + bids, peak if peak is not None else held + bids)
            held += bids - 2 - (2 if i == 0 else 0)
            if i:
                held += 1 + _width(i) - (1 + _width(i - 1) if i > 1 else 0)
        column_bits = 0
        for r, column in enumerate(shape.columns):
            column_bits += _width(column)
            nxtc = shape.columns[r + 1] if r + 1 < len(shape.columns) else None
            pc = largest(None if nxtc is None else blocks[nxtc][2], tail)
            prices = len(symbols) - 2 + _width(pa) + _width(pc)
            book = max(
                end_init,
                books + 4 + before(shape.pa) + _width(pa) + 1,
                books + 6 + before(shape.pc) + _width(pc) + 1,
            )
            active = run_bits + column_bits
            cursor = [2 + _width(len(init) - 1), _width(run) + 2, _width(column) + 2]
            selected = blocks[column][3][0][0][1]
            if chunks:
                hit = selected in sets
                active = max(
                    active + sum(map(_width, chunks)),
                    column_bits + (_width(shape.columns_of[selected]) if hit else 0),
                )
                cursor += (
                    _width(c) + _width(len(blocks[c][3]) - 1) + 1 for c in chunks
                )
                if sets and peak is not None:
                    book = max(book, end_init + peak)
                if not hit:
                    book = max(book, end_init + held + 2)
                if hit:
                    cursor.append(_width(shape.columns_of[selected]) + 2)
            worst = max(worst, prices + book + active + max(cursor) + 2)
    return worst


def _diagram_workspace(n: int, image: _Image) -> int:
    """Price books, last trades and active blocks along each feasible path."""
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
        return fixed + 2 * one + active + cursors[0]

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
    return fixed + 3 + worst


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


def _heaviest_bodies(columns: int, count: int) -> int:
    """Largest total body over ``count`` distinct nonzero chunks.

    A chunk bids once per set bit, 11 plus its column's name width (column
    names take ranks 4 on); the all-ones chunk is one 13-char order.  A
    chunk with z clear bits, i of them on two-letter columns, weighs
    full - 12z - i, so take z ascending, then i ascending.
    """
    wide = sum(name_width(4 + r) == 2 for r in range(columns))
    narrow = columns - wide
    full = 12 * narrow + 13 * wide
    total = 0
    for zeros in range(1, columns):
        for on_wide in range(min(zeros, wide) + 1):
            take = min(count, comb(wide, on_wide) * comb(narrow, zeros - on_wide))
            total += take * (full - 12 * zeros - on_wide)
            count -= take
            if not count:
                return total
    return total + 13 * min(count, 1)


def route_bound(n: int, k: int) -> int:
    """Largest interval program with a k-input tail span at arity n.

    With every input essential there are P = 2^(n-k) top-span values and D
    = min(P, 2^(2^k) - 1) chunk symbols, named by first appearance after
    the init, span and 2^k column names.  Init is 122 + n chars plus each
    chunk's two orders (23 + 2w) and each column's bid (11 + w).  A column
    dispatch block is 35 + w + its threshold's digits; a column block 35 +
    2w.  A chunk block is 58 + 4w with its two resets and its body.  A run
    block is 11 + (n-k) + its one order (13 for a zero run, 11 + w), the
    first run 22 + w.  Runs alternate, so with only
    one-letter chunk names at most every other run is a zero run; else
    every run costs the widest order, less one per chunk named narrower,
    each of which runs at least once.  An ignored input shortens the top
    span: one more 12-char init order against half the runs.
    """
    top, columns = n - k, 1 << k
    runs = 1 << top
    count = min(runs, (1 << columns) - 1)
    names = [name_width(4 + columns + i) for i in range(count)]
    column_names = [name_width(4 + r) for r in range(columns)]
    size = 122 + n
    for r, w in enumerate(column_names):
        size += (11 + w) + (35 + w + (1 if r == 0 else k + 1)) + (35 + 2 * w)
    size += sum(58 + 4 * w for w in names) + _heaviest_bodies(columns, count)
    size += 22 + names[0] + (runs - 1) * (11 + top)
    widest = max(13, 11 + names[-1])
    if widest == 13 and names[-1] == 1:
        return size + 13 * (runs // 2) + 12 * (runs // 2 - 1)
    return size + (runs - 1) * widest - sum(widest - 11 - w for w in names[1:])


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return a Markont source-size bound at arity ``n``: exact through n=6.

    Through n=6 only the DAG ships (S = _size_bound, attained).  From n=7
    the generator ships the smallest of the DAG and the interval routes
    k = 1..5, so S = min(_size_bound(n), route_bound(n, k)).  Each route's
    bound is attained on its own worst table, but there another route is
    smaller, so the minimum is an upper bound only.  Route k races only
    when more than k inputs are essential; a table reading at most five
    ships at most _size_bound(5) + 12n chars, below S from n=7.
    """
    if n <= 6:
        return {"S": _size_bound(n)}
    return {"S": min(_size_bound(n), *(route_bound(n, k) for k in range(1, min(6, n))))}


def _pinned(n: int) -> int:
    """The route setting S at ``n``: 0 for the DAG, else the tail span k."""
    if n <= 6:
        return 0
    bounds = {0: _size_bound(n)} | {k: route_bound(n, k) for k in range(1, 6) if k < n}
    return min(bounds, key=bounds.__getitem__)


def route_sizes(table: str) -> dict[str, int]:
    """The length of the route that sets S; the shipped program is never longer.

    A table with too few essential inputs for that route gives the shipped
    program itself.
    """
    n = len(table).bit_length() - 1
    k = _pinned(n)
    used = essential_inputs(table, n)
    if k == 0:
        parts = _parts(table)
    elif k < len(used):
        parts = _interval_parts(table, n, used, k, k)
    else:
        return {"pinned": len(markont(table))}
    return {"pinned": sum(len(p) if isinstance(p, str) else 1 for p in parts)}
