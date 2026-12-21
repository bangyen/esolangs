"""Character bounds for the widest diagram and the fullest bank."""

from itertools import count, islice
from math import floor, gcd, log10, prod

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.refractran.bank import bank_primes
from esolangs.languages.refractran.generator import (
    bank_widths,
    input_primes,
    label_primes,
)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Every table takes the diagram or a bank, so the least bound holds."""
    return {"S": min(_diagram(n), *(_bank(n, low) for low in bank_widths(n)))}


def _bank(n: int, low: int) -> int:
    """Price each prime at its most uses and each number at a digit past its log.

    The generator's order is the cheapest for the uses a table has, so no
    dearer than this one.  The ``i``-th tag's odd part is at most the ``i``-th
    integer over the tags' primes, and the ``i``-th guard at most the ``i``-th
    prime to every named one.
    """
    width, chunks, high = 1 << low, 1 << (n - low), n - low
    uses = [chunks // 2 + 1] * (width + high) + [2 * width + 1] * (low + 1)
    uses += [3, 2, 1]
    named, own = bank_primes(n, low)
    digits = sum(
        use * log10(prime)
        for use, prime in zip(sorted(uses, reverse=True), named, strict=True)
    )
    labels = 2 * prod(named)
    tags = (value for value in count(1) if pow(own, value.bit_length(), value) == 0)
    guards = (value for value in count(1) if gcd(value, labels * own) == 1)
    digits += sum(log10(2 * tag) for tag in islice(tags, 2 * width))
    digits += sum(map(log10, islice(guards, chunks)))
    fractions = 2 * width + 2 + chunks
    return 1 + 4 * n + 4 * fractions + floor(digits + 1e-6)


def _diagram(n: int) -> int:
    """Price every label at the widest, and each repeated edge as two labels."""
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
    return header + (8 + w) * nodes + selector_digits + edge_digits
