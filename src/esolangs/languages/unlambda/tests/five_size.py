"""Price the Unlambda binding race on numeric cofactors."""

from collections import Counter
from functools import cache

type Cofactor = tuple[int, int]


def _constant(key: Cofactor) -> bool:
    arity, word = key
    return word in (0, (1 << (1 << arity)) - 1)


def _halves(key: Cofactor) -> tuple[Cofactor, Cofactor]:
    arity, word = key
    width = 1 << (arity - 1)
    return (arity - 1, word >> width), (arity - 1, word & ((1 << width) - 1))


@cache
def _counts(key: Cofactor, reach: int) -> Counter[Cofactor]:
    counts: Counter[Cofactor] = Counter()
    if reach > 0 and not _constant(key):
        for child in set(_halves(key)):
            if not _constant(child):
                counts[child] += 1
                counts.update(_counts(child, reach - 1))
    return counts


@cache
def _bound(key: Cofactor) -> int:
    return min(
        (
            3 + _node(key, target) + _tree(target)
            for target, copies in _counts(key, 4).items()
            if copies > 1
        ),
        default=10**9,
    )


@cache
def _tree(key: Cofactor, share: Cofactor | None = None) -> int:
    arity, _ = key
    if _constant(key):
        return 4 + 4 * arity
    if share is not None and share not in _counts(key, arity):
        return _tree(key)
    return min(_node(key, share), _bound(key))


@cache
def _node(key: Cofactor, share: Cofactor | None) -> int:
    arity, word = key
    if arity == 1:
        return 6 + (9 if word == 1 else 16)
    low, high = _halves(key)
    if low == high:
        return 6 + (7 if low == share else _tree(low, share))
    return 19 + sum(
        1 if child == share else 2 + _tree(child, share) for child in (low, high)
    )


def prove_five_input_upper_bound() -> None:
    """Exclude programs above 498 using bindings of the smallest targets."""
    targets = [
        (arity, word) for arity in (1, 2) for word in range(1, (1 << (1 << arity)) - 1)
    ]
    pushes = [26 + _tree(target) for target in targets]
    # Every unequal fork pays 25 plus the standalone children, including
    # two characters for the root application. A single root binding pays
    # 26 plus the pushed body and the two carried children.
    profiles: set[tuple[int, tuple[tuple[int, int], ...]]] = set()
    for word in range(65536):
        key = 4, word
        size = _tree(key)
        assert size <= 246
        if size < 228:  # Even the largest sibling gives at most 498.
            continue
        counts = _counts(key, 3)
        prices = tuple(
            (min(2, counts[target]), _tree(key, target)) for target in targets
        )
        profiles.add((size, prices))
    assert max(size for size, _ in profiles) == 246

    choices = sorted(profiles)
    for index, (left, a) in enumerate(choices):
        for right, b in choices[index:]:
            if 25 + left + right > 498:
                assert any(
                    ac + bc >= 2 and push + at + bt <= 498
                    for push, (ac, at), (bc, bt) in zip(pushes, a, b, strict=True)
                )
    # Equal halves cost at most 254. Constants cost 22.
    for price in (_tree, _node, _bound, _counts):
        price.cache_clear()


def prove_six_input_upper_bound() -> None:
    """Exclude six-input programs above 1020 using five-input profiles.

    A six-input table joins two five-input bodies at the root: 25 plus
    the bodies unbound, or a root binding over a repeated target. Only
    498+498 joins can exceed 1020 (25+497+498 = 1020); equal halves
    cost at most 8+498 = 506 and constants 28. So it suffices to show
    every two 498-bodies share a target whose root binding costs at
    most 1020.

    Bodies are compared as profiles, not tables: a five-input body is
    determined, for size and for the six-root join, by its two
    four-input halves' profiles (size, per-target (copies capped at 2,
    carried price), and presence of each target within reach 4). The
    profile size is an upper bound on the true size -- it prices
    bindings over one- and two-input targets only, missing the
    three-input bindings -- so a true 498-body always has profile
    size 498 (no profile exceeds 498), and a profile binding at most
    1020 bounds the true binding too. The check is therefore over the
    528 distinct 498-body profiles, not the ~100M body pairs.
    """
    targets = [
        (arity, word)
        for arity in (1, 2)
        for word in range(1, (1 << (1 << arity)) - 1)
    ]
    tree_t = [_tree(target) for target in targets]
    pushes = [26 + value for value in tree_t]
    profiles: set[tuple[int, tuple[tuple[int, int], ...], int]] = set()
    for word in range(65536):
        key = 4, word
        size = _tree(key)
        assert size <= 246
        if size < 228:
            continue
        counts3 = _counts(key, 3)
        counts4 = _counts(key, 4)
        prices = tuple(
            (min(2, counts3[target]), _tree(key, target)) for target in targets
        )
        presence4 = 0
        for index, target in enumerate(targets):
            if counts4[target] > 0:
                presence4 |= 1 << index
        profiles.add((size, prices, presence4))
    assert max(size for size, _, _ in profiles) == 246

    five: set[tuple[int, tuple[tuple[int, int], ...]]] = set()
    ordered = sorted(profiles)
    for index, (left, a, a_presence) in enumerate(ordered):
        for right, b, b_presence in ordered[index:]:
            node = 23 + left + right
            bound = 10**9
            for k, ((ac, at), (bc, bt)) in enumerate(zip(a, b, strict=True)):
                if ac + bc >= 2:
                    bound = min(bound, 26 + at + bt + tree_t[k])
            size = min(bound, node)
            if size < 497:
                continue
            carried = []
            for k, ((ac, at), (bc, bt)) in enumerate(zip(a, b, strict=True)):
                if (a_presence | b_presence) & (1 << k):
                    carried.append((min(2, ac + bc), min(23 + at + bt, bound)))
                else:
                    carried.append((min(2, ac + bc), size))
            five.add((size, tuple(carried)))
    bodies = sorted(profile for profile in five if profile[0] == 498)
    assert bodies, "no 498-body profile"
    for index, (left, a) in enumerate(bodies):
        for right, b in bodies[index:]:
            assert any(
                ac + bc >= 2 and push + at + bt <= 1020
                for push, (ac, at), (bc, bt) in zip(pushes, a, b, strict=True)
            ), f"498+498 join without a binding to 1020: {left} {right}"
    for price in (_tree, _node, _bound, _counts):
        price.cache_clear()
