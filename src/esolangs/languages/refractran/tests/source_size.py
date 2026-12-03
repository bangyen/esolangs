"""Exact character cost of the largest reachable decision diagram."""

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.refractran.generator import input_primes, label_exponent


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the maximum node and nonliteral-child counts at every depth."""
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
    k = label_exponent(inputs, nodes)
    header = k + 1 + sum(3 + len(str(prime)) for prime in inputs)
    return {"S": header + (3 * k + 11) * nodes + selector_digits + k * children}
