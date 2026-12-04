"""Simultaneous maxima for IEBEL's emitted reads and jumps."""

from math import isqrt

from esolangs.generation.decision import saturated_residual_levels


def _claims(parents: int, children: int) -> int:
    """Least number of fall-throughs among distinct ordered child pairs."""
    return max(1 + isqrt(parents - 1), (children + 1) // 2)


def _head_discount(n: int, reads: int, jumps: int) -> int:
    """Count decimal cuts that early chain heads must fall below."""
    heads = jumps - reads + 1
    last = reads + jumps + 5
    height = saturated_residual_levels(n)
    depth = n - height - 1
    parents = 1 << depth
    claimed = _claims(parents, 1 << (1 << height))
    # Every claimed child receives this many jumps from unmatched pairs.
    hits = max(0, parents - claimed - (claimed - 1) * (claimed - 2))
    discount = extra = bits = 0
    cut = 10
    while cut <= last:
        # The ith non-root head starts by 2*((n+1-k)*i + 2**k),
        # k=(i-1).bit_length(). Adjacent bands agree at their boundary.
        while (1 << bits) < heads and (2 * (n + 2 - bits) << bits) < cut:
            bits += 1
        early = ((cut - 1) // 2 - (1 << bits)) // (n + 1 - bits)
        early = max(0, min(heads, early))
        discount += early
        # Either a short claimed child costs at least hits more digits, or
        # prefix chains end by the mixed layer until this cut. A missing
        # jump already costs at least six chars after head discounts.
        limit = min(parents - 1, early + hits, early + 6 - extra)
        for i in range(early + 1, limit + 1):
            k = (i - 1).bit_length()
            if (2 * (depth + 1 - k) + 1) * i + (2 << k) >= cut:
                break
            extra += 1
        cut *= 10
    return discount + extra


def layout_counts(n: int, _: str) -> dict[str, int]:
    """Count saturated layers from the two output leaves to the root."""
    reads = jumps = 0
    children = 2
    for depth in reversed(range(n)):
        parents = min(1 << depth, children * children)
        # Singleton parents claim first. An unmatched pair uses two distinct
        # claimed children. Each matched pair exposes at most one unclaimed child.
        singletons = max(0, parents - children * (children - 1))
        jumps += 2 * parents - singletons - _claims(parents, children)
        reads += parents
        children = parents
    return {"B": reads, "J": jumps}


def scaling_terms(n: int, program: str) -> dict[str, int]:
    """Deduct the short addresses forced by early chain heads."""
    counts = layout_counts(n, program)
    return {**counts, "D": _head_discount(n, counts["B"], counts["J"])}
