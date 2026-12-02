"""Verify BrainIf source maxima with all 65,536 sixteen-row blocks available."""

from bisect import bisect_left
from itertools import accumulate, product

from esolangs.languages.brainif.tests.formulas import _upper_chains

P = 65536
STARTS = tuple(accumulate((lines for lines, _ in _upper_chains(P)), initial=1))[:-1]
ATTACHED = tuple(address + 3 * i for i, address in enumerate(STARTS))


def _loss(k: int, ext: int) -> int:
    """Price high heads after moving up to k attachments to the earliest heads."""
    return sum(
        bisect_left(ATTACHED, cut - ext, 1, k)
        - 1
        + bisect_left(STARTS, cut - ext - 3 * k, k)
        - k
        for cut in (100, 1000, 10000, 100000)
    )


def _price(arity: int, d: int, target: int) -> int:
    # At 21 inputs the terminal high parent has 32 rows, otherwise 16.
    extra = P if arity == 21 else 0
    nodes = 2 * P + 275 + extra - d
    generic = 2 * nodes + 1 - (nodes - 1) // 2
    raw = 28 * nodes + 816 + 18 * generic
    if raw <= target:
        return raw
    assert STARTS[P - d - 1] >= 100000
    # Every unselected octet omits all 256 pairs with that left child.
    octets = max(1, 256 - d // 256)
    # At 21 inputs a selection can hide at most one other sixteen-row name.
    matches = max(0, (extra - d + 1) // 2)
    high = (2 * P - 1 - d) // 2
    lower = 21 if d < 16 else max(0, (21 - d) // 2)
    gotos = min(generic, 2 * nodes + 1 - high - matches - octets - lower)
    base = 28 * nodes + 816 + 18 * gotos
    best = 0
    for b in range(1, 257):
        # Missing ordered pairs remove at most 2d octet references.
        before = base - max(0, 511 * (b + 3) - 8 * d)
        k = b if arity == 20 else P
        coarse = before - _loss(k, 110 + (3 * b if extra else 0)) - max(0, 152 - 8 * d)
        if d or coarse < target:
            best = max(best, coarse)
            continue
        for f, t, z in product(range(1, 17), range(1, 5), range(2)):
            root = 152 + 9 * int(bool(z) and (f == 1 or t == 1))
            loss = _loss(k, 3 * (f + t + (b if extra else 0)) + 50 * z)
            best = max(best, before - root - 31 * (f - 1) - 7 * (t - 1) - 3 * z - loss)
    return best


def verify() -> None:
    """Check the complete graph and every positive node deficit."""
    for arity, target in ((20, 7214066), (21, 10819672)):
        nodes = 2 * P + 275 + (P if arity == 21 else 0)
        assert _price(arity, 0, target) == target
        for d in range(1, nodes):
            assert _price(arity, d, target) <= target, (arity, d)
        print("Verified", arity, target)


if __name__ == "__main__":
    verify()
