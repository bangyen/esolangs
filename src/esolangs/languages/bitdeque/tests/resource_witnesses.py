"""Named witnesses for the generated resource bounds."""

from collections.abc import Iterator
from itertools import islice

from esolangs.generation.decision import saturated_residual_levels
from tests.proofs._witnesses import _bitdeque_tokens, _bitdeque_worst


def _named_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_bitdeque_worst(n), _bitdeque_tokens(n)) if n >= 3 else ()


def _late_pairs(order: list[int]) -> Iterator[tuple[int, int]]:
    """Use both directions between late targets before admitting an earlier one."""
    for index, target in enumerate(order):
        for previous in order[:index]:
            yield previous, target
            yield target, previous
        yield target, target


def _pointer_table(n: int) -> str:
    """Fill every node slot and introduce as many children as possible on one edges."""
    blocks = ["01", "10"]
    for height in range(2, n + 1):
        children = len(blocks)
        parents = min(1 << (n - height), (children + 2) ** 2 - 2)
        rows = 1 << (height - 1)
        blocks.extend(("0" * rows, "1" * rows))
        fresh = max(0, children - parents)
        pairs = [(i, i + 1) for i in range(0, 2 * fresh, 2)]
        pairs.extend((i - 1 if i else children, i) for i in range(2 * fresh, children))
        # Put both constants above the last input, enabling the general leaf
        # form. Higher up, repeat late internal targets for longer operands.
        order = list(reversed(range(children)))
        leaves = [children + 1, children]
        order = leaves + order if height == 2 else order + leaves
        used = set(pairs)
        rest = (
            (i, j)
            for i, j in _late_pairs(order)
            if (i, j) not in used and not (i == j >= children)
        )
        pairs.extend(islice(rest, parents - len(pairs)))
        blocks = [blocks[i] + blocks[j] for i, j in pairs]
    mask = sum(1 << (n - i - 1) for i in range(1, n, 2))
    return "".join(blocks[0][i ^ mask] for i in range(1 << n))


def cycle_table(n: int) -> str:
    """Give each canonical word equal frequency, introducing fresh words on one."""
    height = saturated_residual_levels(n)
    width = 1 << height
    alphabet = 1 << width
    pairs = 1 << (n - height - 1)
    words = (
        iter(range(alphabet))
        if pairs == alphabet // 2
        else (
            word
            for shift in range(1, pairs // alphabet + 1)
            for i in range(alphabet)
            for word in (i, (i + shift) % alphabet)
        )
    )
    seen = "".join(f"{word:0{width}b}" for word in words)
    mask = sum(1 << i for i in range(n - 2, -1, -2))
    return "".join(seen[row ^ mask] for row in range(len(seen)))


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    width = 1 << n
    tables: tuple[str, ...] = ()
    tables += ("10" + "01" * (width // 2 - 1),)
    tables += _named_witnesses(n)
    size = ("", "10", "1101", "10110100", "1110110111001011")
    if n >= 6:
        tables += (cycle_table(n),)
    elif n >= 4:
        tables += (_pointer_table(n),)
    if n == 3:
        tables += ("01001011",)
    return (*tables, size[n]) if n < len(size) else tables
