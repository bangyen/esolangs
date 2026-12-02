"""Nine-input slot and ordered-pair bounds; see docs/proofs/qrain-size.md."""

from itertools import permutations

from .test_five_size import _size


def _pair_bound(prices: list[int], w: int, c: int, missing: int, repeats: int) -> int:
    """Cap degrees and price up to 64 pairs at their maximum multiplicity."""
    bounds = []
    for cap in (27, 31, 32, 35, 38, 40, 43):
        adjusted = [min(price, cap) for price in prices]
        adjusted[w] = cap
        edges = sorted(
            (a + b for a, b in permutations(adjusted[1:15], 2)), reverse=True
        )
        candidates = edges[:64] * repeats + [8 + max(adjusted)] * missing
        refund = c * (sum(prices) - sum(adjusted))
        bounds.append(
            2702
            + c
            - (c - 1) * prices[w]
            + refund
            + sum(sorted(candidates, reverse=True)[:64])
        )
    return min(bounds)


def _forced_pair_bound(prices: list[int], w: int, a: int) -> int:
    """Price the two forced (w,a) copies and the remaining 62 octets."""
    adjusted = [min(price, 40) for price in prices]
    adjusted[w] = prices[w] + 8
    edges = sorted(
        (
            adjusted[i] + adjusted[j]
            for i, j in permutations(range(1, 15), 2)
            if (i, j) != (w, a)
        ),
        reverse=True,
    )
    original = (
        2 * (adjusted[w] + adjusted[a])
        + 2 * sum(edges[:31])
        + 21 * (sum(prices) - sum(adjusted))
    )
    return 2702 + 21 - 20 * prices[w] + original - (21 + prices[a]) + 5


def test_nine_input_pair_bound() -> None:
    prices = [_size(3, i, 7, 7, None) for i in range(16)]
    for c in range(2, 65):
        for w in range(1, 15):
            pool = sorted([prices[i] for i in range(1, 15) if i != w] * c, reverse=True)
            pool.extend([8] * 128)
            base = 2702 + c + prices[w]
            for missing in range(129 - c):
                single = base + 8 * missing + sum(pool[: 128 - c - missing])
                if single <= 6916:
                    break  # Each missing slot displaces a price of at least eight.
                for r in range(1, (c + 1) // 2 + 1):
                    bound = min(single, _pair_bound(prices, w, c, missing, r))
                    if r == 1:
                        assert bound <= 6916
                        continue
                    if r <= missing:
                        assert bound - 29 * (r - 1) + r + 3 <= 6916
                    for a in range(1, 15):
                        if a == w:
                            continue
                        reduced = pool.copy()
                        for _ in range(r):
                            reduced.remove(prices[a])
                        available = 128 - c - missing - r
                        if available < 0:
                            continue
                        forced = (
                            base
                            + 8 * missing
                            + r * prices[a]
                            + sum(reduced[:available])
                        )
                        upper = min(forced, bound) - (21 + prices[a]) * (r - 1) + r + 3
                        if upper > 6916:
                            assert (c, missing, r) == (21, 0, 2)
                            assert (
                                upper - 10 <= 6916
                            )  # The other endpoint also emits a tour.
                            assert _forced_pair_bound(prices, w, a) <= 6916
