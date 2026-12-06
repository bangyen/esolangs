"""Price shared routes above the thirteen- through twenty-four-input witnesses."""

import subprocess
import tempfile
from functools import cache
from itertools import pairwise
from pathlib import Path

from esolangs.languages.monotonic_boolfuck.generator import (
    _LEAF,
    _PAIR,
    _READ,
    _consume,
)

from .resource_witnesses import _LATE_PARITY_DEFECTS


def check_size_bound(n: int) -> int:
    """Price shared routes for trees above the measured source maximum."""
    costs = tuple(
        len(_tile_body(f"{value:04b}").replace("><", "")) for value in range(16)
    )
    assert costs == (28, 66, 76, 59, 66, 35, 83, 66, 76, 83, 45, 76, 59, 66, 76, 28)
    defects = _LATE_PARITY_DEFECTS[n - 13]
    loss = 7 * defects - 1
    source = 53 * (1 << n) // 2 - 21 - 7 * defects

    # A skipped branch adds at most ten characters of consumption to
    # one child, so its loss exceeds the sum of both child losses.
    # A constant spends at most 8h+14, leaving the sum of h2 losses.
    for height in range(3, n + 1):
        tiles = 1 << (height - 2)
        assert 106 * tiles - 23 - (8 * height + 14) >= 55 * tiles

    # A higher node combining equal parity children is an additional
    # mark costing at least 23+83-10 = 96. It has no descendant marks.
    if n == 24:
        _check_twenty_four_tail_caps(loss, source)
        return source

    if n == 23:
        _check_twenty_three_tail_caps(loss, source)
        return source

    if n == 22:
        _check_twenty_two_tail_caps(loss, source)
        return source

    if n == 21:
        _check_twenty_one_tail_caps(loss, source)
        return source

    if n == 20:
        _check_twenty_budgets(loss, source)
        return source

    if n == 19:
        _check_nineteen_budgets(loss, source)
        return source

    coarse = (14, 18, 24, 26, 35, 47)[n - 13]
    assert (loss - (96 - 7)) // 7 <= coarse
    assert _loose_shared_price(n, coarse + 2) < source

    if n >= 17:
        if n == 17:
            loose_budget = 38
            groups = ((39, 42), (43, 45), (46, 46), (47, 47))
        else:
            loose_budget = 47
            groups = ((48, 52), (53, 56), (57, 58), (59, 59))
        assert _loose_shared_price(n, loose_budget + 2) < source
        for minimum, budget in groups:
            palette = 6 + (loss - 7 * minimum) // 10
            assert (
                _shared_price(
                    n, budget, palette, cap_repeats=True, minimum_price=source
                )
                < source
            )
        return source

    if n == 16:
        assert _loose_shared_price(n, 32) == 1_675_340 < source
        for minimum, budget in ((31, 34), (35, 37), (38, 38)):
            palette = 6 + (loss - 7 * minimum) // 10
            assert _shared_price(n, budget, palette, cap_repeats=budget == 38) < source
        return source

    # Without higher marks every dirty parent has a dirty child.
    # Group the lower budgets at their greatest width and largest
    # height-two palette. Price the last budget at its own palette.
    budgets = ((defects - 2, coarse + 1), (defects - 1, defects - 1))
    prices = [
        _shared_price(n, budget, min(16, 6 + (loss - 7 * minimum) // 10))
        for budget, minimum in budgets
    ]
    assert max(prices) == (198_672, 433_218, 850_391)[n - 13] < source
    return source


def _check_nineteen_budgets(loss: int, source: int) -> None:
    assert _loose_shared_price(19, 61) < source
    one_mark = 96 - 7
    most_marks = (loss - one_mark) // 7
    assert most_marks == 62
    for budget in range(60, most_marks + 1):
        # Two higher marks would exceed the budget. Reserve the one mark
        # before counting singleton and double-dirty height-three pairs.
        assert 7 * budget + 2 * one_mark > loss
        palette = 6 + (loss - one_mark - 7 * budget) // 10
        h3_cap = 3 + (budget - 1 + 4 * (palette - 2)) // 2
        assert _loose_shared_price(19, budget + 2, palette, h3_cap) < source

    for budget in (60, 61):
        palette = min(16, 6 + (loss - 7 * budget) // 10)
        h3_cap = 2 + (budget + 4 * (palette - 2)) // 2
        assert _loose_shared_price(19, budget + 2, palette, h3_cap) < source

    for minimum, budget in ((62, 66), (67, 69), (70, 71), (72, 73), (74, 74)):
        palette = min(16, 6 + (loss - 7 * minimum) // 10)
        assert (
            _shared_price(
                19, budget, palette, cap_repeats=True, minimum_price=source + 1
            )
            <= source
        )


def _check_twenty_budgets(loss: int, source: int) -> None:
    assert _loose_shared_price(20, 76) < source

    one_mark = 96 - 7
    most_marks = (loss - one_mark) // 7
    assert most_marks == 81
    for budget in range(75, most_marks + 1):
        # Two marks, or even one at height four, would cost too much.
        # Higher levels still obey the ordinary dirty reference cap.
        assert 7 * budget + min(2 * one_mark, 212 - 10 - 7) > loss
        palette = 6 + (loss - one_mark - 7 * budget) // 10
        h3_cap = 3 + (budget - 1 + 4 * (palette - 2)) // 2
        assert (
            _loose_shared_price(20, budget + 2, palette, h3_cap, discount_through=16)
            < source
        )

    for budget in range(75, 86):
        palette = min(16, 6 + (loss - 7 * budget) // 10)
        h3_cap = 2 + (budget + 4 * (palette - 2)) // 2
        assert (
            _loose_shared_price(20, budget + 2, palette, h3_cap, discount_through=17)
            < source
        )

    for minimum, budget in ((86, 89), (90, 91), (92, 92), (93, 93)):
        palette = min(16, 6 + (loss - 7 * minimum) // 10)
        assert (
            _shared_price(
                20, budget, palette, cap_repeats=True, minimum_price=source + 1
            )
            <= source
        )


TWENTY_ONE_SHARED_GROUPS = ((107, 111), (112, 113), (114, 114), (115, 115), (116, 116))


def _check_twenty_one_tail_caps(loss: int, source: int) -> None:
    assert _loose_shared_price(21, 94) < source

    one_mark = 96 - 7
    most_marks = (loss - one_mark) // 7
    assert most_marks == 104
    for budget in range(93, most_marks + 1):
        assert 7 * budget + min(2 * one_mark, 212 - 10 - 7) > loss
        palette = min(16, 6 + (loss - one_mark - 7 * budget) // 10)
        h3_cap = 3 + (budget - 1 + 4 * (palette - 2)) // 2
        assert (
            _loose_shared_price(21, budget + 2, palette, h3_cap, discount_through=17)
            < source
        )

    for budget in range(93, 107):
        palette = min(16, 6 + (loss - 7 * budget) // 10)
        h3_cap = 2 + (budget + 4 * (palette - 2)) // 2
        assert (
            _loose_shared_price(21, budget + 2, palette, h3_cap, discount_through=18)
            < source
        )


def check_twenty_one_shared_budget(minimum: int, budget: int) -> None:
    """Price one group above the loose no-mark cap."""
    defects = _LATE_PARITY_DEFECTS[21 - 13]
    loss = 7 * defects - 1
    source = 53 * (1 << 21) // 2 - 21 - 7 * defects
    palette = min(16, 6 + (loss - 7 * minimum) // 10)
    assert (
        _shared_price(21, budget, palette, cap_repeats=True, minimum_price=source + 1)
        <= source
    )


TWENTY_TWO_SHARED_GROUPS = ((133, 136), (137, 139), (140, 141), (142, 143), (144, 144))


def _check_twenty_two_tail_caps(loss: int, source: int) -> None:
    assert _loose_shared_price(22, 116) < source

    # Above 114 marks, the surplus pays for at most two height-three
    # skips or one height-four skip, and nothing at a greater height.
    assert loss - 7 * 115 < min(3 * 89, 89 + 195, 424 - 10 - 7)
    assert (loss - 89) // 7 == 132
    for budget in range(115, 133):
        for marks, height, excess in ((1, 3, 89), (2, 3, 178), (1, 4, 195)):
            surplus = loss - 7 * budget - excess
            if surplus < 0:
                continue
            palette = min(16, 6 + surplus // 10)
            h3_cap = (
                2
                + (marks if height == 3 else 0)
                + (budget - marks + 4 * (palette - 2)) // 2
            )
            assert (
                _loose_shared_price(
                    22, budget + 2, palette, h3_cap, discount_through=21 - height
                )
                < source
            )

    for budget in range(115, 133):
        palette = min(16, 6 + (loss - 7 * budget) // 10)
        h3_cap = 2 + (budget + 4 * (palette - 2)) // 2
        assert (
            _loose_shared_price(22, budget + 2, palette, h3_cap, discount_through=19)
            < source
        )


def check_twenty_two_shared_budget(minimum: int, budget: int) -> None:
    """Price a group beyond the discounted tail caps."""
    defects = _LATE_PARITY_DEFECTS[22 - 13]
    loss = 7 * defects - 1
    source = 53 * (1 << 22) // 2 - 21 - 7 * defects
    palette = min(16, 6 + (loss - 7 * minimum) // 10)
    assert (
        _shared_price(22, budget, palette, cap_repeats=True, minimum_price=source + 1)
        <= source
    )


_TWENTY_THREE_GROUPS = (
    (166, 169),
    (170, 173),
    (174, 176),
    (177, 178),
    (179, 179),
    (180, 180),
)


def _check_twenty_three_tail_caps(loss: int, source: int) -> None:
    assert _loose_shared_price(23, 144) < source
    assert loss - 7 * 143 < min(3 * 89, 89 + 195, 424 - 10 - 7)
    pending = set()
    for budget in range(143, 181):
        for marks, height, excess in ((0, 0, 0), (1, 3, 89), (2, 3, 178), (1, 4, 195)):
            surplus = loss - 7 * budget - excess
            if surplus < 0:
                continue
            palette = min(16, 6 + surplus // 10)
            h3_cap = (
                2
                + (marks if height == 3 else 0)
                + (budget - marks + 4 * (palette - 2)) // 2
            )
            cap = _loose_shared_price(
                23,
                budget + 2,
                palette,
                h3_cap,
                discount_through=22 - height if marks else 20,
            )
            if cap > source:
                pending.add((budget, marks, height, palette))
    assert {(d, m, h, p) for d, m, h, p in pending if m} == {
        (166, 1, 3, 7),
        (167, 1, 3, 6),
        (168, 1, 3, 6),
    }
    assert {d for d, m, _, _ in pending if not m} == set(range(166, 181))


_TWENTY_FOUR_GROUPS = ((206, 209), (210, 213), (214, 217), (218, 220), (221, 221))


def _check_twenty_four_tail_caps(loss: int, source: int) -> None:
    assert _loose_shared_price(24, 180) < source
    assert loss - 7 * 179 < min(4 * 89, 2 * 195, 424 - 10 - 7)
    pending = set()
    patterns = (
        (0, 0, 0),
        (1, 3, 89),
        (2, 3, 178),
        (3, 3, 267),
        (1, 4, 195),
        (2, 4, 284),
    )
    for budget in range(179, 224):
        for marks, height, excess in patterns:
            surplus = loss - 7 * budget - excess
            if surplus < 0:
                continue
            palette = min(16, 6 + surplus // 10)
            h3_cap = 2 + marks + (budget - marks + 4 * (palette - 2)) // 2
            cap = _loose_shared_price(
                24,
                budget + 2,
                palette,
                h3_cap,
                discount_through=23 - height if marks else 21,
            )
            if cap > source:
                pending.add((budget, marks, height, palette))
    assert {(d, m, h, p) for d, m, h, p in pending if m} == {
        (207, 1, 3, 8),
        (208, 1, 3, 8),
        (209, 1, 3, 7),
        (210, 1, 3, 6),
        (211, 1, 3, 6),
    }
    assert {d for d, m, _, _ in pending if not m} == set(range(206, 224))


def check_compiled_shared_budgets(n: int) -> None:
    """Replay the suffix-pruned rank recurrence for the last budgets."""
    source = check_size_bound(n)
    loss = 7 * _LATE_PARITY_DEFECTS[n - 13] - 1
    budgets = _TWENTY_THREE_GROUPS if n == 23 else _TWENTY_FOUR_GROUPS
    groups = [
        (last, min(16, 6 + (loss - 7 * first) // 10), 0, last + 2, 0)
        for first, last in budgets
    ]
    if n == 23:
        groups.extend(((166, 7, 1, 168, 0), (168, 6, 1, 170, 0)))
    else:
        groups.extend((d, p, 1, d + 2, 0) for d, p in ((208, 8), (209, 7), (211, 6)))
        for budget, palette in ((222, 7), (223, 6)):
            groups.append((budget, palette, 0, 222, 0))
            groups.extend(
                (budget, palette, 0, width, width) for width in range(223, budget + 3)
            )
    code = (
        Path(__file__).resolve().parents[5]
        / "scripts"
        / "monotonic_boolfuck"
        / "late_size_bound.cpp"
    )
    cases = [
        ((10, 8, 6, 1, 1, 10, 0), 24_172),
        ((10, 8, 6, 1, 1, 10, 7), 24_172),
        *(
            ((n, d, p, source + 1, mark, width, peak), 0)
            for d, p, mark, width, peak in groups
        ),
    ]
    with tempfile.TemporaryDirectory() as folder:
        binary = str(Path(folder) / "bound")
        subprocess.run(
            ["c++", "-O3", "-std=c++17", str(code), "-o", binary], check=True
        )
        for arguments, expected in cases:
            result = subprocess.run(
                [binary, *map(str, arguments)],
                capture_output=True,
                text=True,
                check=True,
            )
            assert tuple(map(int, result.stdout.split())) == (
                *arguments[:3],
                expected,
            ), arguments


def _tile_body(tile: str, pending: int = 0) -> str:
    if len(set(tile)) == 1:
        return _consume(pending + len(tile).bit_length() - 1) + _LEAF[int(tile[0])]
    if len(tile) == 2:
        return _consume(pending) + _READ + _PAIR[int(tile[0])]
    left, right = tile[:2], tile[2:]
    if left == right:
        return _tile_body(left, pending + 1)
    return f"{_consume(pending)}{_READ}[>>{_tile_body(right)}>]>[>{_tile_body(left)}>]"


def _band_fixed(parents: int, padding: int) -> int:
    stride = parents + padding
    return (
        parents * (stride + 1)
        + parents * (19 - 2 * parents)
        + (2 * stride - 1) * parents * (parents + 1) // 2
    )


def _any_targets(parents: int, children: int) -> int:
    return children * (children - 1) // 2 + (2 * parents - children) * (children - 1)


def _loose_shared_price(
    n: int,
    width: int,
    h2_cap: int | None = None,
    h3_cap: int | None = None,
    *,
    discount_through: int = -1,
) -> int:
    padding = width + 3
    caps = [min(1 << depth, width) for depth in range(n - 1)] + [4, 2]
    if h2_cap is not None:
        caps[-3] = min(caps[-3], h2_cap)
    if h3_cap is not None:
        caps[-4] = min(caps[-4], h3_cap)
    total = padding + 18
    for depth, (parents, children) in enumerate(pairwise(caps)):
        targets = (
            min(4, 2 * parents) if depth == n - 1 else _any_targets(parents, children)
        )
        band = _band_fixed(parents, padding) + targets * (children + padding)
        total += (
            min(band, _repeat_band_cap(width - 2, padding))
            if depth <= discount_through
            else band
        )
    return total


def _repeat_price(
    dirty_repeats: int, children: int, clean: int, first: int, double: int
) -> int:
    # Every pair can use a dirty rank once, except its unique self-pair.
    # At least first // 2 double pairs precede any higher rank.
    late = double - first // 2
    late_limit = 2 * clean + late + bool(late) - 1
    used = min(dirty_repeats, (children - first - 1) * late_limit)
    full, part = divmod(used, late_limit)
    cost = late_limit * full * (2 * children - 1 - full) // 2
    cost += part * (children - 1 - full)
    early_limit = 2 * clean + double + bool(double) - 1
    remaining = dirty_repeats - used
    if remaining > first * early_limit:
        return -1
    full, part = divmod(remaining, early_limit)
    return (
        cost
        + early_limit * full * (2 * first - 1 - full) // 2
        + part * (first - 1 - full)
    )


def _clean_price(
    first: int, cap: int, repeats: int, clean_parents: int, double: int
) -> int:
    # The clean charge is linear before the low-reference floor rises,
    # then quadratic with its peak at the clipped vertex.
    minimum = max(0, clean_parents - 1)
    allowance = 3 + 2 * double - clean_parents
    if minimum > repeats:
        return -1
    cap = min(cap, allowance + repeats)
    if first >= cap:
        return -1
    plateau = allowance + minimum
    low_end = min(cap, plateau)
    best = minimum * first + (repeats - minimum) * low_end if first < low_end else -1
    high_start = max(first + 1, plateau)
    if high_start <= cap:
        b = max(high_start, min(cap, (repeats + allowance + first) // 2))
        low = b - allowance
        best = max(best, low * first + (repeats - low) * b)
    return best


@cache
def _ranks(
    parent_count: int,
    clean_parents: int,
    first_clean_parent: int,
    child_count: int,
    clean_children: int,
    dirty_refs: int,
    *,
    cap_repeats: bool,
) -> tuple[tuple[int, int], ...]:
    """Upper target charges indexed by the first clean child."""
    dirty_children = child_count - clean_children
    dirty_repeats = dirty_refs - dirty_children
    clean_repeats = 2 * parent_count - dirty_refs - clean_children
    double = dirty_refs - (parent_count - clean_parents)
    singleton = parent_count - clean_parents - double
    if (
        min(dirty_repeats, clean_repeats, double) < 0
        or singleton > 2 * clean_children * dirty_children
        or double > dirty_children**2
    ):
        return ()
    introductions = child_count * (child_count - 1) // 2
    firsts = introductions + dirty_repeats * (child_count - 1)
    if clean_children == 0:
        return ((-1, firsts),) if not clean_repeats else ()

    second_cap = child_count - 1
    if clean_parents:
        # Both clean children are present by the first clean parent.
        # Before it each parent introduces at most one dirty child,
        # plus one more if it is double.
        second_cap = min(
            second_cap, first_clean_parent + min(double, first_clean_parent) + 1
        )
    prices = []
    best = -1
    for a in range(min(child_count - 1, 2 * double + 1), -1, -1):
        charge = (
            _repeat_price(dirty_repeats, child_count, clean_children, a, double)
            if cap_repeats
            else firsts - introductions
        )
        if charge < 0:
            continue
        clean_price = (
            clean_repeats * a
            if clean_children == 1
            else _clean_price(a, second_cap, clean_repeats, clean_parents, double)
        )
        if clean_price >= 0 and charge + clean_price > best:
            # At equal cost, the later rank allows taller next-band targets.
            best = charge + clean_price
            prices.append((a, introductions + best))
    return tuple(prices)


def _repeat_discount(parents: int, children: int, budget: int) -> int:
    """Minimum price lost by charging every repeated target at the last rank."""
    clean_repeats = max(0, 2 * parents - budget - 2)
    doubles = budget - parents + 2
    rank = children - 1
    first = 2 * doubles + 1
    rise = first + 2
    if rank <= rise:
        return 0
    # Beyond this rank, each later index forces another low reference.
    # Minimize the resulting quadratic penalty over the second clean rank.
    late = max(rise, min(rank, (clean_repeats + rise + first) // 2))
    return clean_repeats * (rank - late) + (late - rise) * (late - first)


@cache
def _repeat_band_cap(remaining: int, padding: int) -> int:
    return max(
        _band_fixed(m, padding)
        + (_any_targets(m, u) - _repeat_discount(m, u, remaining)) * (u + padding)
        for m in range(1, remaining + 3)
        for u in range(1, min(2 * m, remaining + 2) + 1)
    )


def _shared_price(
    n: int,
    defects: int,
    h2_cap: int,
    *,
    cap_repeats: bool = False,
    minimum_price: int = 0,
) -> int:
    padding = defects + 5

    @cache
    def suffix_price(depth: int, width: int, remaining: int) -> int:
        total = padding + 18
        while depth < n - 1:
            cap = remaining + 2
            if depth == n - 3:
                cap = min(cap, h2_cap)
            elif depth == n - 4:
                cap = min(cap, 2 + (remaining + 4 * (h2_cap - 2)) // 2)
            child = min(2 * width, cap) if depth < n - 2 else min(2 * width, 4)
            band = _band_fixed(width, padding) + _any_targets(width, child) * (
                child + padding
            )
            total += (
                min(band, _repeat_band_cap(remaining, padding))
                if depth < n - 2
                else band
            )
            depth += 1
            width = child
        return total + _band_fixed(width, padding) + min(4, 2 * width) * (2 + padding)

    states = {(1, 0, defects, -1): 0}
    for depth in range(1, n - 1):
        cap = h2_cap if depth == n - 2 else 1 << depth
        following: dict[tuple[int, int, int, int], int] = {}
        for (parents, clean, remaining, first), size in states.items():
            if (
                minimum_price
                and size + suffix_price(depth - 1, parents, remaining) < minimum_price
            ):
                continue
            fixed = size + _band_fixed(parents, padding)
            for children in range(1, min(2 * parents, cap, remaining + 2) + 1):
                stride = children + padding
                if minimum_price:
                    rank_cap = _any_targets(parents, children) - _repeat_discount(
                        parents, children, remaining
                    )
                    stage_ceiling = fixed + stride * rank_cap
                for child_clean in (2,) if clean else range(3):
                    if children < child_clean:
                        continue
                    distinct_dirty = children - child_clean
                    for refs in range(
                        max(parents - clean, distinct_dirty),
                        min(remaining, 2 * (parents - clean)) + 1,
                    ):
                        loss = remaining - (refs - distinct_dirty)
                        if (
                            minimum_price
                            and stage_ceiling + suffix_price(depth, children, loss)
                            < minimum_price
                        ):
                            continue
                        for child_first, charge in _ranks(
                            parents,
                            clean,
                            first,
                            children,
                            child_clean,
                            refs,
                            cap_repeats=cap_repeats,
                        ):
                            key = (children, child_clean, loss, child_first)
                            cost = fixed + charge * stride
                            following[key] = max(following.get(key, 0), cost)
        # A later first clean rank only raises the next band's cap.
        # At fixed widths, greater remaining loss, rank and cost dominate.
        if not following and minimum_price:
            return minimum_price - 1
        states = {}
        peaks: dict[tuple[int, int], list[int]] = {}
        for key, cost in sorted(following.items(), reverse=True):
            children, clean, _, first = key
            scores = peaks.setdefault((children, clean), [-1] * (children + 1))
            rank = first + 1
            if cost > scores[rank]:
                states[key] = cost
                for earlier in range(rank, -1, -1):
                    if scores[earlier] >= cost:
                        break
                    scores[earlier] = cost

    return max(
        size
        + _band_fixed(parents, padding)
        + _any_targets(parents, children) * (children + padding)
        + _band_fixed(children, padding)
        + min(4, 2 * children) * (2 + padding)
        + padding
        + 18
        for (parents, _, _, _), size in states.items()
        for children in range(1, min(4, 2 * parents) + 1)
    )
