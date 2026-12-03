"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from functools import cache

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


def size_terms(n: int, _: str) -> dict[str, int]:
    """Bound rule copies by distinct subtables and incoming edges per side."""
    caps = level_caps(n)
    rank = 0
    width, capacity, end = 1, 88, 88
    widths = []
    for nodes in reversed(caps):
        rank += nodes
        while rank > end:
            width += 1
            capacity *= 88
            end += capacity
        widths.append(width)
    widths.reverse()
    rules = 0
    for h, nodes in enumerate(caps, 1):
        copies = 1 if h == n else 2 * min(nodes, caps[h])
        child = widths[h - 2] if h > 1 else 1
        rules += copies * (39 + widths[h - 1] + 2 * child + len(str(h + 2)))
    # Four fixed stacks (63, 59, 59, 71 chars), n input stacks (85),
    # n slots, separators, and two occurrences of each heading number.
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = (2 if n == 1 else 4) * (26 + len(str(n + 4)) + len(str(n + 3)))
    return {"S": fixed + leaves + rules}
