"""Price the carry race on integer cofactors without constructing source."""

from collections import Counter
from functools import cache

type Node = tuple[int, int]


def constant(node: Node) -> bool:
    n, word = node
    return word == 0 or word == (1 << (1 << n)) - 1


def halves(node: Node) -> tuple[Node, Node]:
    n, word = node
    half = 1 << (n - 1)
    return (n - 1, word >> half), (n - 1, word & ((1 << half) - 1))


@cache
def carries(node: Node, levels: int) -> Counter[Node]:
    result: Counter[Node] = Counter()
    if levels and not constant(node):
        for half in set(halves(node)):
            if not constant(half):
                result[half] += 1
                result.update(carries(half, levels - 1))
    return result


def reaches(node: Node, target: Node) -> bool:
    n, word = node
    depth, part = target
    if depth > n:
        return False
    chunk = 1 << depth
    mask = (1 << chunk) - 1
    return any((word >> offset) & mask == part for offset in range(0, 1 << n, chunk))


@cache
def cost(node: Node, carry: Node | None = None) -> int:
    if carry == node:
        return 1
    if carry is not None and not reaches(node, carry):
        return 1 + cost(node)
    if constant(node):
        return node[0] + 3
    low, high = halves(node)
    inline = (
        1 + cost(low, carry)
        if low == high
        else 7 + cost(low, carry) + cost(high, carry)
    )
    if carry is not None:
        return inline + 1
    return min(
        inline,
        min(
            (
                2 + cost(other) + cost(node, other)
                for other, copies in carries(node, 4).items()
                if copies > 1
            ),
            default=inline,
        ),
    )


def prove_six_input_upper_bound() -> None:
    """Exclude tables above 516 using only two- and four-row root carries."""
    groups: dict[int, set[tuple[tuple[Node, int], ...]]] = {}
    for word in range(65536):
        node = 4, word
        size = cost(node)
        assert size <= 129
        # A five-input half needs 235. Its other child costs at most 129.
        if size >= 99:
            profile = tuple(
                (target, cost(node, target)) for target in sorted(carries(node, 3))
            )
            groups.setdefault(size, set()).add(profile)
    # At an unequal fork a one-sided carry loses to buying the same carry
    # in its child. Only targets present in both profiles can improve it.
    # Equal halves cost at most 130 and cannot reach the five-input cutoff.
    grouped = {size: [dict(p) for p in profiles] for size, profiles in groups.items()}
    targets = tuple(
        (arity, word) for arity in (1, 2) for word in range(1, (1 << (1 << arity)) - 1)
    )
    push = {t: 10 + cost(t) for group in grouped.values() for p in group for t in p}
    five: set[tuple[int, tuple[int, ...]]] = set()
    for a_size, left in grouped.items():
        for b_size, right in grouped.items():
            inline = 7 + a_size + b_size
            if a_size > b_size or inline < 235:
                continue
            for index, a in enumerate(left):
                for b in right[index:] if a_size == b_size else right:
                    size = inline
                    for t in a.keys() & b.keys():
                        size = min(size, push[t] + a[t] + b[t])
                        if size < 235:
                            break
                    if size >= 235:
                        profile = tuple(
                            8 + a.get(t, a_size + 1) + b.get(t, b_size + 1)
                            if t in a or t in b
                            else 0
                            for t in targets
                        )
                        five.add((size, profile))
    assert len(five) == 2400
    assert max(size for size, _ in five) == 241
    # At six inputs, either inline costs at most 516 or both halves
    # cost at least 235. A larger carry can only improve the options below.
    choices = sorted(five)
    pushes = tuple(push[t] for t in targets)
    for index, (a_size, a) in enumerate(choices):
        for b_size, b in choices[index:]:
            if 41 + a_size + b_size <= 516:
                continue
            assert any(
                x and y and 34 + extra + x + y <= 516
                for extra, x, y in zip(pushes, a, b, strict=True)
            )
    cost.cache_clear()
    carries.cache_clear()
