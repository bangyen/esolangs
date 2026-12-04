"""Emitted rule counts and peak stack payload for StackFlow diagrams."""

from collections import Counter
from functools import cache

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.languages.stackflow.generator import _POOL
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


def _spelling(frequencies: Counter[int]) -> int:
    """Extra characters beyond one letter per mention on one stack."""
    width, left, capacity = 1, len(_POOL), len(_POOL)
    extra = 0
    for uses, names in sorted(frequencies.items(), reverse=True):
        remaining = names
        while remaining:
            take = min(left, remaining)
            extra += take * uses * (width - 1)
            remaining -= take
            left -= take
            if not left:
                width += 1
                capacity *= len(_POOL)
                left = capacity
    return extra


def size_terms(n: int, _: str) -> dict[str, int]:
    """Price each continuation stack at its maximum balanced name frequencies."""
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = (2 if n == 1 else 4) * (26 + len(str(n + 4)) + len(str(n + 3)))
    rules = 42 + len(str(n + 2))  # Root rule, on stack 1 only.
    frequencies: Counter[int] = Counter()
    for height, names in enumerate(level_caps(n - 1), 1):
        rules += 2 * names * (42 + len(str(height + 2)))
        # One target per parent occurrence; at most two rule copies of
        # each ordered pair, with either child or either bit on the other side.
        incoming = min(1 << (n - height - 1), 2 * names * (names + 2))
        uses, rem = divmod(incoming, names)
        frequencies[1 + uses] += names - rem
        frequencies[2 + uses] += rem
    extra = _spelling(frequencies)
    frequencies[2] += 1  # Root definition and initial stack entry.
    return {"S": fixed + leaves + rules + extra + _spelling(frequencies)}
