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
    chars = 375 + 6 * n  # fixed text and both leaves
    for depth in range(n - 1, -1, -1):
        slots = 1 << depth
        nodes = min(slots, children**2)
        branches = min(slots, children * (children - 1))
        chars += 77 * nodes + 59 * branches
        degree, heavy = divmod(nodes + branches, children)
        weights[degree + 1] = weights.get(degree + 1, 0) + children - heavy
        weights[degree + 2] = weights.get(degree + 2, 0) + heavy
        children = nodes
    weights[2] = weights.get(2, 0) + 1  # the declaration and the root call
    return chars + _name_extra(weights)


def _record_chars(n: int) -> int:
    """Price one body per internal state, with two references per parent."""
    weights: dict[int, int] = {}
    children = 2
    chars = 553 + 56 * n
    for depth in range(n - 1, -1, -1):
        nodes = min(1 << depth, children**2)
        if depth == n - 1:
            chars += 20 * nodes  # The final child IDs are literal answers.
        else:
            chars += 24 * nodes
            degree, heavy = divmod(2 * nodes, children)
            weights[degree + 1] = weights.get(degree + 1, 0) + children - heavy
            weights[degree + 2] = weights.get(degree + 2, 0) + heavy
        children = nodes
    weights[2] = weights.get(2, 0) + 1
    return chars + _name_extra(weights)


def _tails_chars(k: int) -> int:
    """Inline ``2^k`` tails through k = 3, else one call to ``_t{k}``."""
    return 7 * (1 << k) - 1 if k <= 3 else 52 + len(str(k))


def _named_chars(n: int) -> int:
    """Price the named-chunk route: the same for every nonconstant table.

    2^h globals of 2^(n-h)/4 hex digits each (T/4 in all), one 67-char
    conditional tail read per hex and nibble index bit, and a doubling
    ``_t{k}`` helper per k from 4.  From n = 12 bytes take T/8 symbols: a
    read moves past them, and the binding loop and its strings cost more
    than the sixteen digits.
    """
    high = min(4, (n - 1) // 3 + 1)

    def price(digit: int, fixed: int) -> int:
        b = n - high - digit
        reads = sum(67 + _tails_chars(k) for k in (*range(b), *range(digit)))
        helpers = sum(15 + len(str(k)) + 2 * _tails_chars(k - 1) for k in range(4, b))
        return fixed + (1 << (n - digit)) + reads + helpers

    best = price(2, 788)
    if n >= 12:
        best = min(best, price(3, 1393))
    return 26 * high + (1 << high) * (high + 12) + best


def _chars(n: int, _: str) -> int:
    """The balanced witness reaches the smallest ceiling.

    The named route caps every nonconstant table from n = 4 and beats the
    chunk tree on the witness, so the tree needs no term.
    """
    best = min(_inline_chars(n), _record_chars(n))
    return min(best, _named_chars(n)) if n >= 4 else best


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
