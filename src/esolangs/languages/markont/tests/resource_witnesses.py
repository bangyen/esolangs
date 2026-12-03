"""Ordered child pairs attaining the sweep and emitted-size bounds."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from itertools import islice, pairwise, product

from esolangs.languages.markont.proof_formulas import level_caps, name_width


def _pairs(widths: list[int], probe: int, internal: int) -> Iterator[tuple[int, int]]:
    groups: dict[int, list[int]] = defaultdict(list)
    for index, width in enumerate(widths):
        groups[width].append(index)
    prices: dict[int, list[Iterable[tuple[int, int]]]] = defaultdict(list)
    for left, indices in groups.items():
        prices[24 + probe + left].append(product((-1,), indices))
        prices[23 + probe + left].append(product(indices, (-1,)))
        prices[23 + 2 * left].append(zip(indices, indices, strict=True))
        for right, others in groups.items():
            distinct = ((i, j) for i, j in product(indices, others) if i != j)
            prices[35 + probe + left + right].append(distinct)
    for price in sorted(prices, reverse=True):
        for pairs in prices[price]:
            for pair in pairs:
                if pair != (internal, internal):
                    yield pair


def _size_table(n: int) -> str:
    """Fill each layer, introduce every child, then favor the widest names."""
    caps = level_caps(n)
    starts = [n + 2]
    for parents in caps[:-1]:
        starts.append(starts[-1] + parents)
    # Leaf names follow all internal names, in order of their levels.
    leaf_rank = starts[-1] + sum(c < 2 * p for p, c in pairwise(caps))
    blocks: list[str] = []
    for depth in reversed(range(n)):
        parents, internal = caps[depth : depth + 2]
        leaf = internal < 2 * parents
        zero = "0" * (1 << (n - depth - 1))
        children = [*blocks, *(["1" * len(zero)] if leaf else [])]
        count = len(children)
        # When the count is odd, repeat the last internal name: it is
        # already introduced and at least as wide as the first.
        cover = (
            [(i, i + 1 if i + 1 < count else i - 1) for i in range(0, count, 2)]
            if count > 1
            else []
        )
        leaf_rank -= leaf
        if len(cover) < parents:
            widths = [name_width(starts[depth + 1] + i) for i in range(internal)]
            if leaf:
                widths.append(name_width(leaf_rank))
            used = set(cover)
            remaining = (
                p
                for p in _pairs(widths, name_width(depth + 1), internal)
                if p not in used
            )
            cover.extend(islice(remaining, parents - len(cover)))
        children.append(zero)  # Zero edges use index -1.
        blocks = [children[i] + children[j] for i, j in cover]
    return blocks[0]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table attaining the worst command count."""
    finite = (
        "01",
        "0110",
        "01100011",
        "0110100000111101",
        "01101000001111010100101100011110",
    )
    if n <= len(finite):
        return finite[n - 1], _size_table(n)
    k = 1
    while 1 << (k + 1) <= n - k - 1:
        k += 1
    width = 1 << k
    count = (1 << width) - 1
    pairs = 1 << (n - k - 1)
    first = count ^ (1 << (width - 2))

    def mask(index: int) -> str:
        return f"{1 + (first - 1 + index) % count:0{width}b}"

    shift = (count + 1) // 2 if pairs < count else 1
    execution = "".join(mask(i) + mask(i + shift + i // count) for i in range(pairs))
    return execution, _size_table(n)
