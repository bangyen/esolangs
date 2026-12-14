"""Four-row slot and ordered-pair bounds; see docs/proofs/qrain-size.md."""

from functools import cache
from itertools import accumulate, permutations

import pytest

from .test_five_size import _size


@cache
def _pair_prices(
    prices: tuple[int, ...], w: int, cap: int, selected_price: int, forced: int | None
) -> tuple[list[int], int, int, int, int]:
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
    bad_price = 8 + max(adjusted)
    better = sum(price >= bad_price for price in edges)
    forced_price = (
        0
        if forced is None
        else selected_price + (8 if forced == 0 else adjusted[forced])
    )
    return (
        list(accumulate(edges, initial=0)),
        better,
        bad_price,
        forced_price,
        sum(prices) - sum(adjusted),
    )


def _adjusted_pairs(
    prices: tuple[int, ...],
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
    prefix, better, bad_price, forced_price, refund = _pair_prices(
        prices, w, cap, selected_price, forced
    )
    reserved = 0 if forced is None else repeats
    slots = pairs - reserved
    if forced == 0:
        missing -= repeats
    # Missing octets can only improve on the cheaper intact octets.
    bad = min(missing, max(0, slots - better * repeats))
    full, extra = divmod(slots - bad, repeats)
    if full + (extra > 0) >= len(prefix):
        return 0  # Too few distinct intact pairs to fill these slots.
    charge = (
        prefix[full] * repeats + (prefix[full + 1] - prefix[full]) * extra
        if extra
        else prefix[full] * repeats
    )
    return charge + bad * bad_price + reserved * forced_price + c * refund


@pytest.mark.parametrize(
    ("n", "maximum"), [(9, 6916), (10, 13627), (11, 27034), (12, 53825)]
)
@pytest.mark.medium
def test_ordered_pair_bound(n: int, maximum: int) -> None:
    for w in range(1, 15):
        _check_ordered_pair_bound(n, maximum, w)


@pytest.mark.medium
@pytest.mark.parametrize(
    ("n", "maximum"),
    [(13, 107392), pytest.param(14, 214519, marks=pytest.mark.slow)],
)
@pytest.mark.parametrize("w", range(1, 15))
def test_large_ordered_pair_bound(n: int, maximum: int, w: int) -> None:
    # The unsplit thirteen-input proof hit the 30 s stop on CI (a71e87990).
    _check_ordered_pair_bound(n, maximum, w)


def _check_ordered_pair_bound(n: int, maximum: int, w: int) -> None:
    slots = 1 << (n - 2)
    pairs = slots // 2
    framing = 15 * n + 7 + 20 * slots
    prices = tuple(_size(3, i, 7, 7, None) for i in range(16))
    for c in range(2, pairs + 1):
        ordered = sorted((prices[i] for i in range(1, 15) if i != w), reverse=True)
        full, extra = divmod(slots - c, c)
        base = framing + c + prices[w]
        if (
            full < len(ordered)
            and base + c * sum(ordered[:full]) + extra * ordered[full] <= maximum
        ):
            continue
        pool = [price for price in ordered for _ in range(c)]
        pool.extend([8] * max(0, slots - c - len(pool)))
        prefix = list(accumulate(pool[: slots - c], initial=0))
        for missing in range(slots + 1 - c):
            single = base + 8 * missing + prefix[slots - c - missing]
            if single <= maximum:
                break  # Each missing slot displaces a price of at least eight.
            base_pair = framing + c - (c - 1) * prices[w]
            # Relaxing the repeat limit can only increase a capped pair charge.
            # Skip the entire prefix already covered before deducting sharing.
            low, high = 1, (c + 1) // 2 + 1
            while low < high:
                mid = (low + high) // 2
                charge = _adjusted_pairs(prices, w, c, missing, mid, pairs, 40, 40)
                if base_pair + charge <= maximum:
                    low = mid + 1
                else:
                    high = mid
            for r in range(low, (c + 1) // 2 + 1):
                if r > 1 and single - 29 * (r - 1) + r + 3 <= maximum:
                    break
                bound = single
                minimum_body = 29 if r <= missing else 32
                saving = minimum_body * (r - 1) - r - 3 if r > 1 else 0
                for cap in (40, 32, 35, 31, 34, 38, 43):
                    charge = _adjusted_pairs(prices, w, c, missing, r, pairs, cap, cap)
                    bound = min(bound, base_pair + charge)
                    if bound - saving <= maximum:
                        break
                if r == 1:
                    assert bound <= maximum
                    continue
                if r <= missing and bound - 29 * (r - 1) + r + 3 > maximum:
                    # Without w the two slots cost at least eight each.
                    assert bound - 36 * (r - 1) + r + 3 <= maximum
                    charged = min(
                        _adjusted_pairs(
                            prices, w, c, missing, r, pairs, t, t + offset, 0
                        )
                        for t in (31, 32, 35, 40, 42)
                        for offset in (-1, 0, 1)
                    )
                    assert base_pair + charged - 29 * (r - 1) + r + 3 <= maximum
                if bound - 32 * (r - 1) + r + 3 <= maximum:
                    continue
                for a in range(1, 15):
                    if a == w:
                        continue
                    available = slots - c - missing - r
                    if available < 0:
                        continue
                    forced = base + 8 * missing + r * prices[a] + prefix[available]
                    upper = min(forced, bound) - (21 + prices[a]) * (r - 1) + r + 3
                    if upper <= maximum:
                        continue
                    # The other endpoint costs at least eleven unless it is w.
                    assert upper - 10 * (r - 1) <= maximum
                    charged = min(
                        _adjusted_pairs(
                            prices, w, c, missing, r, pairs, t, prices[w] + boost, a
                        )
                        for t in (31, 32, 35, 40, 42)
                        for boost in (
                            0,
                            4,
                            8,
                            12,
                            t - prices[w],
                            t - 1 - prices[w],
                            t + 1 - prices[w],
                        )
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
                        assert base_pair + payload - 3 * (21 + prices[a]) + 7 <= maximum
