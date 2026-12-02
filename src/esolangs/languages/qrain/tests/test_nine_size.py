"""Nine- and ten-input slot and ordered-pair bounds; see docs/proofs/qrain-size.md."""

from itertools import permutations

import pytest

from .test_five_size import _size


def _adjusted_pairs(
    prices: list[int],
    w: int,
    c: int,
    missing: int,
    repeats: int,
    pairs: int,
    cap: int,
    selected_price: int,
    forced: int | None = None,
) -> int:
    """Refund adjusted endpoint prices after bounding the heaviest pair slots."""
    adjusted = [min(price, cap) for price in prices]
    adjusted[w] = selected_price
    edges = sorted(
        (
            adjusted[i] + adjusted[j]
            for i, j in permutations(range(1, 15), 2)
            if (i, j) != (w, forced)
        ),
        reverse=True,
    )
    reserved = 0 if forced is None else repeats
    slots = pairs - reserved
    candidates = edges[:slots] * repeats + [8 + max(adjusted)] * missing
    charge = sum(sorted(candidates, reverse=True)[:slots])
    if forced is not None:
        charge += repeats * (adjusted[w] + adjusted[forced])
    return charge + c * (sum(prices) - sum(adjusted))


@pytest.mark.parametrize(("n", "maximum"), [(9, 6916), (10, 13627)])
def test_ordered_pair_bound(n: int, maximum: int) -> None:
    slots = 1 << (n - 2)
    pairs = slots // 2
    framing = 15 * n + 7 + 20 * slots
    prices = [_size(3, i, 7, 7, None) for i in range(16)]
    for c in range(2, pairs + 1):
        for w in range(1, 15):
            pool = sorted([prices[i] for i in range(1, 15) if i != w] * c, reverse=True)
            pool.extend([8] * slots)
            base = framing + c + prices[w]
            for missing in range(slots + 1 - c):
                single = base + 8 * missing + sum(pool[: slots - c - missing])
                if single <= maximum:
                    break  # Each missing slot displaces a price of at least eight.
                for r in range(1, (c + 1) // 2 + 1):
                    if r > 1 and single - 29 * (r - 1) + r + 3 <= maximum:
                        continue
                    base_pair = framing + c - (c - 1) * prices[w]
                    bound = min(
                        single,
                        base_pair
                        + min(
                            _adjusted_pairs(prices, w, c, missing, r, pairs, t, t)
                            for t in (31, 34, 35, 38, 40, 43)
                        ),
                    )
                    if r == 1:
                        assert bound <= maximum
                        continue
                    if r <= missing:
                        assert bound - 29 * (r - 1) + r + 3 <= maximum
                    for a in range(1, 15):
                        if a == w:
                            continue
                        reduced = pool.copy()
                        for _ in range(r):
                            reduced.remove(prices[a])
                        available = slots - c - missing - r
                        if available < 0:
                            continue
                        forced = (
                            base
                            + 8 * missing
                            + r * prices[a]
                            + sum(reduced[:available])
                        )
                        upper = min(forced, bound) - (21 + prices[a]) * (r - 1) + r + 3
                        if upper <= maximum:
                            continue
                        # The other endpoint costs at least eleven unless it is w.
                        assert upper - 10 * (r - 1) <= maximum
                        charged = min(
                            _adjusted_pairs(
                                prices, w, c, missing, r, pairs, t, prices[w] + boost, a
                            )
                            for t in (31, 35, 40, 42)
                            for boost in (0, 4, 8, 12)
                        )
                        if (
                            base_pair + charged - (21 + prices[a]) * (r - 1) + r + 3
                            > maximum
                        ):
                            assert (n, c, missing, r) == (10, 41, 0, 4)
                            assert {w, a} == {7, 13}
                            # At least eleven endpoints lie outside the six core types.
                            payload = (
                                41 * prices[w]
                                + 41 * (43 + 43 + 40 + 40)
                                + 40 * 32
                                + 11 * 31
                            )
                            assert (
                                base_pair + payload - 3 * (21 + prices[a]) + 7
                                <= maximum
                            )
