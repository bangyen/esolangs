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
