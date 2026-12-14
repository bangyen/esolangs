"""Five-input source maximum. The fixed reader and print suffix cost 81.

A single shared body always fits the 159 remaining commands. A subtree
entered and returned at its own flag costs at most 14 commands per remaining
input along one path: the two-sided test charges at most 9 locally and 5
for travel to/from the next flag. The one-sided test charges at most 3
plus 2 for its bit and 6 for its child. Equal halves skip a test. The last
test costs at most 14 including its result flip. A constant or activation
is cheaper. Moving from/to other endpoints adds their distances to the flag.
Thus the main path (result 10 to pending flag 5 or 7) costs at most 85,
the definition at most 42, and dispatch and return at most 8. The race
can only shorten this single body.

For size, a full two-sided parent costs 11 plus its moves and its two
branches. When visiting and returning to child flags, the outward and
return moves add 9, so a parent costs at most 20 plus its two child tours.
Bypassing an equal half or taking a single guard also fits this allowance.
The 4-, 8- and 16-row tours cost at most 43, 106 and 232, respectively.
A pending activation costs one in place of its tour. A folded or single-
guard root needs at most one 232-character half, 3 guard characters and
30 moves, even before adding the 81-character reader/suffix and the largest
106-character definition with 13 dispatch/return characters.

Only four- and eight-row blocks can repeat after sibling folding. Sharing
an eight-row block replaces at least two of four octets. The top three
tests cost at most 60 plus the root entry/exit moves (9+4). Including two
activations, two remaining octets, one definition and dispatch gives
81+73+2+3*106+3+5 = 482. For a full root in the remaining cases, pair
its half sizes and require the selected four-row block to have maximal
live multiplicity. Without any repeat, all live nonconstant blocks differ.
"""

from collections import Counter, defaultdict
from functools import cache
from itertools import permutations, product

import pytest

type Live = tuple[int, ...]


@cache
def _live(depth: int, value: int) -> Live:
    span = 1 << (5 - depth)
    if value in (0, (1 << span) - 1):
        return ()
    if depth == 3:
        return (value,)
    zero, one = divmod(value, 1 << (span // 2))
    left = _live(depth + 1, zero)
    return left if zero == one else left + _live(depth + 1, one)


def _size(depth: int, value: int, start: int, end: int, shared: int | None) -> int:
    """Text from start through one subtree and back to end."""
    span = 1 << (5 - depth)
    bit = 2 * depth
    flag = bit + 1
    if depth == 3 and value == shared:
        return abs(start - flag) + 1 + abs(flag - end)
    if value == 0:
        return abs(start - end)
    if value == (1 << span) - 1:
        return abs(start - 10) + 2 + abs(10 - end)
    zero, one = divmod(value, 1 << (span // 2))
    if zero == one:
        return _child_size(depth + 1, zero, start, end, shared)
    if zero == 0:
        body = _child_size(depth + 1, one, bit, bit, shared)
        return abs(start - bit) + 3 + body + abs(bit - end)
    one_size = _child_size(depth + 1, one, flag, bit, shared)
    zero_size = _child_size(depth + 1, zero, flag, flag, shared)
    return abs(start - flag) + 11 + one_size + zero_size + abs(flag - end)


# Cache only eight-row and smaller fragments; sixteen-row halves are visited once.
_child_size = cache(_size)


def test_five_input_tour_prices() -> None:
    for depth, maximum in ((2, 106), (3, 43)):
        flag = 2 * depth + 1
        assert (
            max(
                _size(depth, value, flag, flag, None)
                for value in range(1 << (1 << (5 - depth)))
            )
            == maximum
        )


@pytest.mark.medium
@pytest.mark.parametrize("shared", [None, *range(1, 15)])
def test_five_input_half_pairs(shared: int | None) -> None:
    halves: tuple[defaultdict[tuple[int, int], set[Live]], ...] = (
        defaultdict(set),
        defaultdict(set),
    )
    for value in range(1 << 16):
        live = _live(1, value)
        if shared is None and len(set(live)) < len(live):
            continue
        copies = live.count(shared) if shared is not None else 0
        for end, bins in enumerate(halves):
            bins[_size(1, value, 1, end, shared), copies].add(live)
    # The root enters from 10 and leaves its flag 1 for 10 or pending flag 7.
    overhead = 81 + 9 + 11 + 9
    if shared is not None:
        overhead = 81 + 9 + 11 + 6 + 3 + _size(3, shared, 7, 7, None) + 3
    for ((a, left_count), left), ((b, right_count), right) in product(
        halves[0].items(), halves[1].items()
    ):
        copies = left_count + right_count
        if a + b + overhead <= 536 or (shared is not None and copies < 2):
            continue
        for first, second in product(left, right):
            if shared is None:
                assert not set(first).isdisjoint(second)
            else:
                assert max(Counter(first + second).values()) > copies


def _payload(slots: int, prices: list[int], copies: int) -> int:
    """Maximum charge with each listed price usable at most copies times."""
    ordered = sorted(prices, reverse=True)
    used = min(slots, len(prices) * copies)
    full, extra = divmod(used, copies)
    return (
        copies * sum(ordered[:full])
        + (extra * ordered[full] if extra else 0)
        + 8 * (slots - used)
    )


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (5, 536),
        (6, 981),
        (7, 1849),
        (8, 3570),
        (9, 7004),
        (10, 13857),
        (11, 27541),
        (12, 54894),
        (13, 109592),
        (14, 218973),
    ],
)
def test_tour_multiplicity_maximum(n: int, expected: int) -> None:
    """Count retained four-row slots and displaced parent tours."""
    slots = 1 << (n - 2)
    # The four-row flag is always three cells from the result. Translating
    # it to cell seven gives exactly the prices used in the half-pair check.
    prices = [_size(3, value, 7, 7, None) for value in range(1, 15)]
    fixed = 15 * n + 4 + 20 * slots
    peak = fixed + _payload(slots, prices, 1)
    # See docs/proofs/qrain-size.md for the saved branches and dispatch cost.
    for level in range(n - 3):
        span = 1 << level
        for copies in range(2, slots // (2 * span) + 1):
            removed = (copies - 1) * span
            retained = slots - removed
            overhead = fixed - 20 * (copies - 1) * (span - 1) + copies + 3
            if span == 1:
                # Only the definition still emits the selected four-row block.
                payload = max(
                    price + _payload(retained - 1, prices[:i] + prices[i + 1 :], copies)
                    for i, price in enumerate(prices)
                )
            else:
                payload = _payload(retained, prices, removed + 1)
                if n in (8, 9, 10, 11, 12, 13, 14):
                    assert (
                        overhead + payload
                        <= {
                            8: 3552,
                            9: 6764,
                            10: 13627,
                            11: 27034,
                            12: 53825,
                            13: 107392,
                            14: 214519,
                        }[n]
                    )
            peak = max(peak, overhead + payload)
    assert peak == expected
    # Above seven inputs the total excess over a price of 167/5 is 162/5.
    assert sum(max(0, 5 * price - 167) for price in prices) == 162


def test_eight_input_pair_bound() -> None:
    """Refine the single four-row definition when its bound exceeds 3552."""
    prices = [_size(3, i, 7, 7, None) for i in range(16)]
    for copies in range(2, 33):
        for w in range(1, 15):
            others = prices[1:w] + prices[w + 1 : 15]
            base = 1407 + copies + prices[w]
            single = base + _payload(64 - copies, others, copies)
            if single <= 3552:
                continue
            assert base + 8 + _payload(63 - copies, others, copies) <= 3552
            assert single - 27 <= 3552
            adjusted = [min(price, 40) for price in prices]
            adjusted[w] = 40
            refund = copies * (sum(prices) - sum(adjusted))
            pairs = sorted((a + b for a, b in permutations(adjusted, 2)), reverse=True)
            assert base - copies * prices[w] + refund + sum(pairs[:32]) <= 3552
