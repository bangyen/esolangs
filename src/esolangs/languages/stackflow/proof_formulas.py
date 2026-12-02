"""Peak stack payload over both continuations of each decision node."""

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
