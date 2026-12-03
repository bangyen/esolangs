"""Witnesses for the finite source maxima."""

from collections import defaultdict
from collections.abc import Iterator
from itertools import islice, product

from esolangs.languages.bruijndejx.generator import _name_length


def _wide_pairs(count: int, issued: int) -> Iterator[tuple[int, int]]:
    """After the initial cycle, fill with the most expensive unused pairs."""
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(count):
        groups[_name_length(issued + i)].append(i)
    pairs: dict[int, list[tuple[list[int], list[int]]]] = defaultdict(list)
    for left, first in groups.items():
        for right, second in groups.items():
            pairs[left + right + 2].append((first, second))
    for price in sorted(pairs.keys() | {w + 1 for w in groups}, reverse=True):
        for first, second in pairs[price]:
            for i, j in product(first, second):
                if i != j and j != (i + 1) % count:
                    yield i, j
        for i in groups.get(price - 1, ()):
            yield i, i


def _wide_table(n: int) -> str:
    height = 1
    issued = 0
    while 1 << (height + 1) <= n - height - 3:
        issued += 1 << (1 << height)
        height += 1
    rows = 1 << height
    count = 1 << rows
    costs = [3, 3]
    for _ in range(height):
        costs = [
            2 + left + (right if i != j else 0)
            for i, left in enumerate(costs)
            for j, right in enumerate(costs)
        ]
    parents = 1 << (n - height - 2)
    pairs = [(i, (i + 1) % count) for i in range(count)]
    pairs.extend(islice(_wide_pairs(count, issued), parents - count))
    uses = [0] * count
    for i, j in pairs:
        uses[i] += 1
        uses[j] += i != j
    # Align frequent slots with expensive inline bodies. References in
    # the shared candidate depend only on the slots' first encounter order.
    slots = sorted(range(count), key=uses.__getitem__)
    masks = sorted(range(count), key=costs.__getitem__)
    blocks = [""] * count
    for slot, mask in zip(slots, masks, strict=True):
        blocks[slot] = f"{mask:0{rows}b}"
    paired = [blocks[i] + blocks[j] for i, j in pairs]
    return "".join(block + paired[(i + 1) % parents] for i, block in enumerate(paired))


def resource_tables(n: int) -> tuple[str, ...]:
    """Attain the proved source maxima."""
    size = (
        "10",
        "1110",
        "11101001",
        "1110110110000100",
        "00010010011110111011011100100001",
    )
    if 6 <= n <= 12:
        masks = (1, 2, 3, 4, 6, 7, 8, 9) if n == 6 else range(16)
        blocks = [f"{m:04b}" for m in masks]
        # Cyclic offsets make distinct parents while distributing references
        # evenly. At twelve inputs all 256 ordered eight-row blocks appear.
        offsets = 1 << max(0, n - 8)
        paired = [
            b + blocks[(i + offset) % len(blocks)]
            for offset in range(1, offsets + 1)
            for i, b in enumerate(blocks)
        ]
        if n >= 8:
            paired = [b + paired[(i + 1) % len(paired)] for i, b in enumerate(paired)]
        return ("".join(paired),)
    if n >= 13:
        return (_wide_table(n),)
    return (size[n - 1],) if 1 <= n <= len(size) else ()
