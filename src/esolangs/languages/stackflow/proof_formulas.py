"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from collections import Counter
from functools import cache
from itertools import pairwise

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
        count, extra = divmod(copies[h] + incoming, nodes)
        frequencies[count] += nodes - extra
        frequencies[count + 1] += extra
    width, left, capacity = 1, 88, 88
    for count in sorted(frequencies, reverse=True):
        names = frequencies[count]
        while names:
            take = min(left, names)
            rules += take * count * (width - 1)
            names -= take
            left -= take
            if not left:
                width += 1
                capacity *= 88
                left = capacity
    return rules


def size_terms(n: int, _: str) -> dict[str, int]:
    """Bound copies and child mentions jointly where internal pairs run out."""
    # The finite-name estimate first beats the diagram estimate at 417.
    # Reading an essential input requires at least one named node.
    if n >= 417:
        supply: int = sum(88**width for width in range(1, 64))
        reads = min(n, supply)
        digits = len(str(reads + 4))
        # With k essential levels, at most 2*(supply-k) nodes belong
        # to levels containing multiple nodes. A singleton parent cannot
        # spell the same child on both sides: its input would be ignored.
        # Each doubly defined child needs a left edge from a multi-node
        # parent level, and each parent supplies only one such edge.
        rule = 39 + 3 * 63 + digits
        per_read = 85 + 2 + 2 * (digits - 1)

        def variable(k: int) -> int:
            copies = supply + min(supply - 1, 2 * (supply - k))
            return copies * rule + k * per_read

        # The slope changes sign at (supply+1)/2; price its two neighbors.
        middle = (supply + 1) // 2
        peak = max(variable(min(reads, middle)), variable(min(reads, middle + 1)))
        fixed = 252 + 62 + 4 * n + 6 + 8 * (digits - 1)
        return {"S": fixed + 4 * (26 + 2 * digits) + peak}
    caps = level_caps(n)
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
