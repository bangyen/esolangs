"""Build diagrams attaining both early leaves and the capped node count."""

from itertools import chain, islice, product
from random import Random

from esolangs.languages.combientiem.proof_formulas import (
    block_inputs,
    layer_caps,
    node_terms,
)


def _widths(depth: int, nodes: int) -> list[int]:
    """Distribute nodes among reachable layers, deepest first on a tie."""
    caps = layer_caps(depth)
    low, high = 1, max(caps)
    while low < high:
        mid = (low + high + 1) // 2
        if sum(min(c, mid) for c in caps) <= nodes:
            low = mid
        else:
            high = mid - 1
    widths = [min(c, low) for c in caps]
    extra = nodes - sum(widths)
    # Capping adjacent widths together preserves children <= 2*parents
    # and parents <= (children+2)^2-2. Rounding a plateau up by one
    # preserves both since the smaller width is at least one.
    for d in reversed(range(depth)):
        if extra and widths[d] < caps[d]:
            widths[d] += 1
            extra -= 1
    return widths


def _table(n: int, nodes: int) -> str:
    depth = min(n, nodes)
    widths = _widths(depth, nodes)
    blocks = ["01", "10"][: widths[-1]]
    for d in reversed(range(depth - 1)):
        count = widths[d]
        width = len(blocks[0])
        children = ["0" * width, "1" * width, *blocks]
        end = len(children)
        cover = [(i, i + 1 if i + 1 < end else d % 2) for i in range(2, end, 2)]
        if len(blocks) == 2 and count >= 2:
            # Both bits occur early while both nonconstant children survive.
            cover = [(0, 2), (3, 1)]
        used = set(cover)
        rest = (
            ab
            for ab in product(range(end), repeat=2)
            if ab not in used and ab not in ((0, 0), (1, 1))
        )
        blocks = [
            children[a] + children[b] for a, b in islice(chain(cover, rest), count)
        ]
    (table,) = blocks
    if n == depth:
        return table
    return "".join(bit * (1 << (n - depth)) for bit in table)


def every_block(n: int, k: int) -> str:
    """Return a table holding every block of ``2^k`` answers, shuffled.

    The dearest comes first: at index zero every digit is rewritten.
    """
    first = {1: "11", 2: "1110", 3: "10" * 4}[k]
    blocks = [f"{i:0{1 << k}b}" for i in range(1 << (1 << k))]
    blocks.remove(first)
    rng = Random(1847)
    blocks += rng.choices(blocks, k=(1 << (n - k)) - len(blocks) - 1)
    rng.shuffle(blocks)
    return first + "".join(blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a full-length path through a full diagram, or a full table."""
    if n < 6:
        return (_table(n, node_terms(n, "")["C"]),)
    return (every_block(n, max(2, block_inputs(n))),)
