"""Character bound over the largest reachable decision diagram."""

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.refractran.generator import input_primes, label_primes


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the maximum node and nonliteral-child counts at every depth.

    ``C`` nodes take at most ``2C`` labels (a counter each, a marker where
    an edge needs one), each at most ``w`` digits.  Each nonroot node has
    one bare edge from its first parent; the other ``V - C + 1`` child
    edges are a product of two labels, and a literal edge is 2 or 3 times
    a marker.
    """
    inputs = input_primes(n)
    height = saturated_residual_levels(n)
    nodes = children = selector_digits = 0
    for depth, prime in enumerate(inputs):
        remaining = n - depth
        count = 1 << depth
        edges = 2 * count
        if remaining <= height + 1:
            alphabet = 1 << (1 << (remaining - 1))
            nonconstant = alphabet - 2
            count = min(count, alphabet * (alphabet - 1))
            both = min(count, nonconstant * (nonconstant - 1))
            edges = 2 * both + min(count - both, 4 * nonconstant)
        nodes += count
        children += edges
        selector_digits += count * len(str(prime))
    w = len(str(label_primes(inputs, 2 * nodes)[-1]))
    header = w + sum(3 + len(str(prime)) for prime in inputs)
    edge_digits = (
        w * (nodes - 1)
        + 2 * w * (children - nodes + 1)
        + (w + 1) * (2 * nodes - children)
    )
    return {"S": header + (8 + w) * nodes + selector_digits + edge_digits}
