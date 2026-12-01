"""Exact source prices for maximal layers and balanced references."""

from esolangs.languages.quassaunt.generator import _ALPHABET
from tests.proofs._diagram_bounds import capped_level, worst_diagram


def witness(n: int) -> str:
    """Exercise the former widest-ID diagram in the small resource corpus."""
    return worst_diagram(
        n, lambda node, _: len(str(node)), 1 + len(str(capped_level(n)))
    )


def _chars(n: int, _: str) -> int:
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
