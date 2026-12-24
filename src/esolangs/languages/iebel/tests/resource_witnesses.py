"""IEBEL path and emitted-size witnesses."""

from collections.abc import Iterator
from itertools import islice
from math import isqrt

from tests.support.witness_tables import saturated_residual_levels


def _claims(parents: int, children: int) -> int:
    """Least number of fall-throughs among distinct ordered child pairs."""
    return max(1 + isqrt(parents - 1), (children + 1) // 2)


def numbered_blocks(n: int) -> tuple[str, int]:
    """Pack distinct w-bit words in order; return the table and word count."""
    height = saturated_residual_levels(n)
    if height + (1 << height) < n:
        height += 1
    width = 1 << height
    count = 1 << (n - height)
    return "".join(f"{i:0{width}b}" for i in range(count)), count


def _jump_pairs(parents: int, children: int) -> Iterator[tuple[int, int]]:
    """Claim the minimum children, then use distinct pairs of claimed children."""
    claimed = _claims(parents, children)
    if children == 2 and parents == 4:
        # Alternating the two rows attains the character ceiling at n=5 and 6.
        for left in range(2):
            yield (left, 1 - left)
            yield (left, left)
        return
    used: set[tuple[int, int]] = set()
    if claimed == children:
        loops = max(0, parents - children * (children - 1))
        yield from ((i, i) for i in range(loops))
        for i in range(loops, children):
            pair = ((i + 1) % children, i)
            used.add(pair)
            yield pair
    else:
        for i in range(claimed):
            yield claimed + i % (children - claimed), i
    remaining = (
        (left, right)
        for left in range(claimed)
        for right in range(claimed)
        if left != right and (left, right) not in used
    )
    yield from islice(remaining, parents - claimed)


def jump_table(n: int) -> str:
    """Expose each layer in the order that maximizes its jumps."""
    layers = []
    children = 2
    for depth in reversed(range(n)):
        parents = min(1 << depth, children * children)
        ranks: dict[int, int] = {}
        layer = []
        for left, right in _jump_pairs(parents, children):
            # A repeated parent cannot introduce a child. First-seen ranks
            # therefore preserve the lower layer's chosen pair order.
            a = ranks.setdefault(left, len(ranks))
            b = ranks.setdefault(right, len(ranks))
            layer.append((a, b))
        layers.append(layer)
        children = parents
    row = [0]
    for layer in reversed(layers):
        row = [child for parent in row for child in layer[parent]]
    return "".join(map(str, row))
