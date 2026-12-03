"""Read blocks and jump lines in IEBEL's greedy fallthrough layout."""

from math import isqrt


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Bound the reads B and jumps J over distinct child pairs at each depth."""
    reads = jumps = 0
    for depth in range(n):
        positions = 1 << depth
        child_inputs = n - depth - 1
        if child_inputs >= depth.bit_length():
            # More child tables than parent positions, even before pairing.
            nodes = splits = positions
        else:
            children = 1 << (1 << child_inputs)
            nodes = min(positions, children * children)
            splits = min(positions, children * (children - 1))
        # If h children were claimed, every unmatched parent has two distinct
        # claimed children (singletons go first). There are at most h(h-1)
        # such pairs, hence at most h² parents and h >= ceil(sqrt(parents)).
        reads += nodes
        jumps += splits + min(splits, nodes - 1 - isqrt(nodes - 1))
    return {"B": reads, "J": jumps}
