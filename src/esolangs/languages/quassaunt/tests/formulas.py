"""Exact source prices for maximal layers and balanced references."""

from esolangs.languages.quassaunt.generator import _ALPHABET
from tests.proofs._diagram_bounds import capped_level, worst_diagram


def witness(n: int) -> str:
    """Exercise the former widest-ID diagram in the small resource corpus."""
    return worst_diagram(
        n, lambda node, _: len(str(node)), 1 + len(str(capped_level(n)))
    )


def _inline_chars(n: int) -> int:
    """Price the maximal graph with balanced incoming references at each depth."""
    weights: dict[int, int] = {}
    children = 2
    chars = 380 + 6 * n  # fixed text and both leaves
    for depth in range(n - 1, -1, -1):
        slots = 1 << depth
        nodes = min(slots, children**2)
        branches = min(slots, children * (children - 1))
        chars += 79 * nodes + 59 * branches
        degree, heavy = divmod(nodes + branches, children)
        weights[degree + 2] = weights.get(degree + 2, 0) + children - heavy
        weights[degree + 3] = weights.get(degree + 3, 0) + heavy
        children = nodes
    weights[3] = weights.get(3, 0) + 1  # two declarations and the root call
    return chars + _name_extra(weights)


def _record_chars(n: int) -> int:
    """Price one body per internal state, with two references per parent."""
    weights: dict[int, int] = {}
    children = 2
    chars = 566 + 56 * n
    for depth in range(n - 1, -1, -1):
        nodes = min(1 << depth, children**2)
        if depth == n - 1:
            chars += 22 * nodes  # The final child IDs are literal answers.
        else:
            chars += 26 * nodes
            degree, heavy = divmod(2 * nodes, children)
            weights[degree + 2] = weights.get(degree + 2, 0) + children - heavy
            weights[degree + 3] = weights.get(degree + 3, 0) + heavy
        children = nodes
    weights[3] = weights.get(3, 0) + 1
    return chars + _name_extra(weights)


def _packed_hex_chars(n: int) -> int:
    """Price the base-16 chunked tree for n >= 7 with distinct 2^b-bit chunks."""
    b = n - 3 - (n > 8)
    high = n - b
    nodes = (1 << high) - 1
    leaves = 1 << (high - 1)
    # Each tail helper from _t3 adds 246 chars; b = 4 needs no _t2 call.  A
    # two-digit name (from _t10) adds one char per use: three of its own and
    # two in the next helper's body.
    wide = max(0, b - 12)
    fixed = 1534 if b == 4 else 1946 + 246 * (b - 6) + max(0, 5 * wide - 2)
    fixed += 56 * high
    body = leaves * (5 + (1 << (b - 1))) + (nodes - leaves) * 11 + nodes * 15
    return fixed + body + _name_extra({3: nodes})


def _chars(n: int, _: str) -> int:
    """All layouts reach their ceiling on balanced/distinct-chunk tables."""
    best = min(_inline_chars(n), _record_chars(n))
    return min(best, _packed_hex_chars(n)) if n >= 7 else best


def _name_extra(weights: dict[int, int]) -> int:
    chars = 0
    # Index names by width tiers, assigning shorter names to heavier users.
    width, capacity = 1, len(_ALPHABET)
    remaining = capacity
    for weight, frequency in sorted(weights.items(), reverse=True):
        count = frequency
        while count:
            if not remaining:
                width += 1
                capacity *= len(_ALPHABET)
                remaining = capacity
            take = min(remaining, count)
            chars += (width - 1) * weight * take
            remaining -= take
            count -= take
    return chars
