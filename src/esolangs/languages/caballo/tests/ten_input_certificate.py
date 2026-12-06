"""Price every ten-input Caballo tree above the 8,284-character witness."""

from collections.abc import Iterator
from functools import cache, partial
from itertools import combinations, pairwise, product

from esolangs.languages.monotonic_boolfuck.tests.size_certificate import (
    _repeat_discount,
)

from .size_certificate import (
    _BALANCE,
    _COST,
    _feasible,
    _ordinary_profiles,
    _populations,
    _ranked_prices,
    _tail_price,
)
from .test_boolean_caballo import _caballo_stage

_TARGET = 8_284
_LOSS = 33 * (1 << 8) - 12 + 10 + 10 - _TARGET - 1
_EARLY = 96 + sum(_caballo_stage(a, b) for a, b in pairwise((1, 2, 4, 8, 16)))
_FULL_PREFIX = _EARLY + _caballo_stage(16, 32)

type _Widths = tuple[int, int, int, int]
type _Requirements = set[tuple[int, int]]


def _unrestricted(parents: int, children: int) -> int:
    fixed = 15 + 15 * parents + parents * parents
    return (
        fixed
        + children * (children - 1) // 2
        + (2 * parents - children) * (children - 1)
    )


@cache
def _priced_stage(width: int, children: int, dirty: int) -> int:
    return max(
        _unrestricted(m, u) - _repeat_discount(m, u, dirty)
        for m in range(1, min(width, dirty + 2) + 1)
        for u in range(1, min(2 * m, children, dirty + 2) + 1)
    )


@cache
def _coarse(h5: int, h4: int, h3: int, h2: int) -> int:
    return _EARLY + sum(
        _caballo_stage(a, b) for a, b in pairwise((16, h5, h4, h3, h2, 4))
    )


def _ordinary_widths() -> dict[_Widths, _Requirements]:
    shapes: dict[tuple[int, int, int], int] = {}
    for loss, balance, defects, kinds, singletons, dominant in _ordinary_profiles(
        _LOSS, 0
    ):
        if balance == 0 and loss > _LOSS - 2:
            continue
        key = defects, min(16, 2 + kinds), singletons
        shapes[key] = min(shapes.get(key, defects), dominant)
    profiles: dict[_Widths, _Requirements] = {}
    for (defects, h2, singletons), dominant in shapes.items():
        # A raw motif has at most sixteen singleton h4 states. Every
        # extra copy and every double h3 spends a slot in a multidefect h4.
        overflow = max(0, dominant - 12)
        h4_cap = min(64, defects + 2 - (overflow + 1) // 2)
        for h4 in range(1, h4_cap + 1):
            spare = defects - h4 + 2
            doubles = min((defects - singletons) // 2, spare, 2 * spare - overflow)
            h3_cap = min(2 * h4, 2 + min(singletons + doubles, defects - dominant))
            if _coarse(32, h4, h3_cap, h2) <= _TARGET:
                continue
            for h3 in range(1, h3_cap + 1):
                extra = max(0, h3 - 2 - singletons)
                if _rough_price(h4, h3, h2, defects, extra) > _TARGET:
                    profiles.setdefault((h4, h3, h2, defects), set()).add(
                        (extra, overflow)
                    )
    return profiles


@cache
def _rough_price(h4, h3, h2, defects, extra):
    return (
        _FULL_PREFIX
        + _priced_stage(32, h4, defects)
        + _priced_stage(h4, h3, defects - extra)
        + _priced_stage(h3, h2, defects)
        + _caballo_stage(h2, 4)
    )


def _references(m, u, q, clean):
    fixed = _unrestricted(m, u)
    if not clean:
        return fixed if q == 2 * m else 0
    if clean == 1:
        return fixed - (2 * m - q - 1) * max(0, u - 1 - (2 * (q - m) + 1))
    return fixed - _repeat_discount(m, u, q)


def _parent_widths(h4, clean, q) -> Iterator[int]:
    for m in range(32, (h4 - 1) // 2, -1):
        if max(h4 - clean, m - (2 if clean == 2 else 0)) <= q <= 2 * m - clean and (
            clean or q == 2 * m
        ):
            yield m


@cache
def _before(h4, clean, q):
    return max(
        (
            _caballo_stage(16, m) + _references(m, h4, q, clean)
            for m in _parent_widths(h4, clean, q)
        ),
        default=0,
    )


@cache
def _head_ranks(h4, clean, q, floor):
    best: dict[int, int] = {}
    for m in _parent_widths(h4, clean, q):
        incoming = _caballo_stage(16, m)
        if incoming + _references(m, h4, q, clean) < floor:
            continue
        for rank, price in _ranked_prices(m, h4, q, clean):
            total = incoming + price
            if total >= floor:
                best[rank] = max(best.get(rank, 0), total)
    return tuple(best.items())


@cache
def _after(h3, clean, h2, budget):
    return max(
        (
            _unrestricted(h3, u)
            - _repeat_discount(h3, u, budget)
            + _caballo_stage(u, 4)
            for u in range(1, min(2 * h3, h2, budget + 2) + 1)
            if not clean or u >= 2
        ),
        default=0,
    )


def _allocations(h4, h3, defects, requirements):
    """Charge duplicate references once across the three mixed bands."""
    for clean4, clean3 in product(range(3), repeat=2):
        if clean4 and clean3 != 2:
            continue
        dirty4, dirty3 = h4 - clean4, h3 - clean3
        if min(dirty4, dirty3) < 0:
            continue
        for q4 in range(dirty4, defects + 1):
            head = _before(h4, clean4, q4)
            if not head:
                continue
            for q3 in range(
                max(dirty4, dirty3), min(2 * dirty4, defects - q4 + dirty4) + 1
            ):
                if q3 > 2 * h4 - clean3 or (not clean3 and q3 != 2 * h4):
                    continue
                budget = defects - (q4 - dirty4) - (q3 - dirty3)
                if any(
                    budget >= dirty3 + extra and overflow <= defects + q3 - 2 * dirty4
                    for extra, overflow in requirements
                ):
                    yield clean4, clean3, q4, q3, budget, head


@cache
def _population_options(defects, kinds, exact):
    return tuple(
        (palette, population)
        for k in ((kinds,) if exact else range(1, kinds + 1))
        for _, palette in _feasible(defects, k, _LOSS)
        if 0 not in palette
        for population in _populations(palette, defects, _LOSS)
    )


@cache
def _singleton_roles(defects, kinds, exact):
    capacities: dict[int, int] = {}
    for _, population in _population_options(defects, kinds, exact):
        widths = {0: 0}
        for count in population:
            next_widths: dict[int, int] = {}
            for slots, width in widths.items():
                for n in range(min(4, count) + 1):
                    key = slots + n
                    next_widths[key] = max(
                        next_widths.get(key, 0), width + min(count, 4 * n)
                    )
            widths = next_widths
        for n, width in widths.items():
            capacities[n] = max(capacities.get(n, 0), width)
    return tuple(capacities.items())


@cache
def _raw_width(cap, defects, clean3, dirty4, dirty3, remaining, budget):
    singleton4 = max(0, 2 * dirty4 - remaining)
    doubles = min(remaining - dirty4, budget - dirty3)
    for width in range(cap, 0, -1):
        if clean3 and width < 3:
            continue
        kinds = width - (2 if clean3 else 0)
        exact = bool(clean3)
        if any(
            max(0, dirty3 - doubles) <= n <= dirty3 and bound >= singleton4
            for n, bound in _singleton_roles(defects, kinds, exact)
        ):
            return width
    return 0


@cache
def _min_sparse(defects, kinds, singleton3, singleton4):
    best = defects + 1
    for palette, population in _population_options(defects, kinds, exact=False):
        balance = sum(_BALANCE[t] * n for t, n in zip(palette, population, strict=True))
        loss = sum(_COST[t] * n for t, n in zip(palette, population, strict=True))
        if (
            loss <= _LOSS - 2 * (balance == 0)
            and sum(min(n, 4) for n in population) >= singleton3
            and sum(min(n, 16) for n in population) >= singleton4
        ):
            best = min(best, population[palette.index(8)] if 8 in palette else 0)
    return best


@cache
def _single_price(ranks, a, b, count, released):
    introductions = sorted((j + (a if j < b - 1 else b) for j in ranks), reverse=True)
    required = max(0, len(introductions) - released)
    optional = introductions[required:] + [
        charge
        for j in ranks
        for charge in ((j + a, j + b, j + b) if j < b - 1 else (j + a, j + a, j + b))
    ]
    rest = count - required
    if not 0 <= rest <= len(optional):
        return -1
    return sum(introductions[:required]) + sum(sorted(optional, reverse=True)[:rest])


def _double_pools(dirty, sparse, a):
    initial = first = 0
    pools: tuple[list[int], list[int], list[int]] = ([], [], [])
    for j in dirty:
        for k in dirty:
            if j == k:
                continue
            outside = (j not in sparse) + (k not in sparse)
            if a > 1 and (j, k) == (0, 1):
                initial, first = outside, 1
            else:
                pools[outside].append(j + k)
    return initial, first, tuple(sorted(row, reverse=True) for row in pools)


def _double_price(pools, kept, outside):
    best = -1
    for both in range(min(outside // 2, kept, len(pools[2])) + 1):
        for one in range(min(outside - 2 * both, kept - both, len(pools[1])) + 1):
            zero = kept - both - one
            if zero <= len(pools[0]):
                best = max(
                    best,
                    sum(pools[0][:zero]) + sum(pools[1][:one]) + sum(pools[2][:both]),
                )
    return best


@cache
def _sparse_price(m, u, q, pure, a, b, *, slack):
    """Price the sixteen sparse singleton slots and their possible omissions."""
    mixed = m - pure
    doubles = q - mixed
    dirty = tuple(j for j in range(u) if j not in (a, b))
    best = -1
    for sparse in combinations(dirty, 4):
        if sum(j not in sparse for j in dirty if j < a - 1) > slack:
            continue
        initial, first, pools = _double_pools(dirty, sparse, a)
        other = tuple(j for j in dirty if j not in sparse)
        for missing in range(slack + 1):
            outside = slack - missing
            if outside < initial:
                continue
            singles = 16 - missing
            sparse_price = _single_price(sparse, a, b, singles, 2 * doubles)
            other_price = _single_price(other, a, b, mixed - doubles - singles, outside)
            double_price = _double_price(pools, doubles - (a > 1), outside - initial)
            if min(sparse_price, other_price, double_price) >= 0:
                best = max(
                    best,
                    pure * (a + b) + sparse_price + other_price + first + double_price,
                )
    return best


@cache
def _sparse_ceiling(slack):
    return partial(_sparse_price, slack=slack)


def _sparse_slack(h4, h3, h2, defects, clean4, clean3, q4, q3, budget):
    if clean3 != 2:
        return 99
    dirty4, dirty3 = h4 - clean4, h3 - clean3
    single3 = max(0, 2 * dirty3 - budget)
    single4 = max(0, dirty4 + q4 - defects)
    sparse = _min_sparse(defects, h2 - 2, single3, single4)
    # A sparse raw tile occurs at most once in each ordinary h3.
    # A singleton gives sixteen h4 slots. A double h4 covers two
    # more, and raw occurrences outside the h3 references cover the rest.
    return 16 + 2 * (q3 - dirty4) + (defects - q3) - sparse


def _ranked_bound(widths, requirements, *, marks=0, sparse=False):
    h4, h3, h2, defects = widths
    best = 0
    for clean4, clean3, q4, q3, budget, head in _allocations(
        h4, h3, defects, requirements
    ):
        if not marks:
            h2_cap = _raw_width(
                h2,
                defects,
                clean3,
                h4 - clean4,
                h3 - clean3,
                defects - q4 + h4 - clean4,
                budget,
            )
            if not h2_cap:
                continue
        else:
            h2_cap = h2
        tail = _after(h3, clean3, h2_cap, budget + marks)
        middle = _references(h4, h3, q3, clean3)
        needed = _TARGET + 1 - _EARLY - tail
        if head + middle < needed:
            continue
        ceiling = None
        if sparse:
            slack = _sparse_slack(
                h4, h3, h2_cap, defects, clean4, clean3, q4, q3, budget
            )
            if slack < 0:
                continue
            if slack <= 3:
                ceiling = _sparse_ceiling(slack)
        for first4, before in _head_ranks(h4, clean4, q4, (needed - middle) // 32 * 32):
            if before + middle < needed:
                continue
            for first3, band in _ranked_prices(
                h4, h3, q3, clean3, clean4, first4, ceiling=ceiling
            ):
                if before + band < needed:
                    continue
                final = tail
                if not marks:
                    final = min(
                        tail,
                        _tail_price(
                            h3,
                            clean3,
                            first3,
                            h2_cap,
                            budget,
                            defects,
                            joint=False,
                            limit=_LOSS,
                        ),
                    )
                best = max(best, _EARLY + before + band + final)
    return best


def _check_ordinary() -> None:
    for widths, requirements in _ordinary_widths().items():
        if _ranked_bound(widths, requirements) > _TARGET:
            assert _ranked_bound(widths, requirements, sparse=True) <= _TARGET, widths


type _Marker = tuple[int, int, int, int, int, int, int, int]

_CLEAN = {
    4: {"0110", "1001"},
    8: {"01101001", "10010110"},
    16: {
        "0110100110010110",
        "1001011001101001",
    },
}


def _shortcut_profiles(height: int) -> set[_Marker]:
    from esolangs.languages.caballo.generator import _tree

    half_size = 1 << (height - 1)
    zero = "0" * half_size
    full_price = 33 * (1 << (height - 2)) - 12
    profiles = set()
    for bits in product("01", repeat=half_size):
        half = "".join(bits)
        for table in (half + half, zero + half, half + zero):
            loss = full_price - (len(_tree(table, height)) if "1" in table else 0)
            if loss <= _LOSS:
                # The shared program can still reach labels from the
                # halves discarded by a shortcut in the tree.
                hidden = [
                    len({table[i : i + u] for i in range(0, len(table), u)} - _CLEAN[u])
                    if u < len(table)
                    else 0
                    for u in (4, 8, 16)
                ]
                profiles.add(
                    (
                        loss,
                        table.count("1") - half_size,
                        *hidden,
                        int(height == 3),
                        int(height == 4),
                        int(height == 5),
                    )
                )
    return profiles


def _combine_marks() -> set[_Marker]:
    three, four, five = (_shortcut_profiles(h) for h in (3, 4, 5))
    assert (min(three)[0], min(four)[0], min(five)[0]) == (26, 59, 125)
    assert _LOSS < 33 * 8 - 7
    classes = sorted(three | four | five)
    active: set[_Marker] = {(0, 0, 0, 0, 0, 0, 0, 0)}
    result: set[_Marker] = set()
    # Count disjoint topmost shortcuts. The loss below one is already
    # charged to its representative table.
    for _ in range(_LOSS // 26):
        following: set[_Marker] = set()
        for left in active:
            for right in classes:
                if left[0] + right[0] > _LOSS:
                    break
                following.add(tuple(x + y for x, y in zip(left, right, strict=True)))
        active = following
        result.update(active)
    return result


def _ordinary_frontiers():
    """Index the largest singleton count at each signed palette width."""
    ordinary = _ordinary_profiles(_LOSS - 26, 24)
    low = min(row[1] for row in ordinary)
    high = max(row[1] for row in ordinary)
    span = high - low + 1
    grids: dict[tuple[int, int], bytearray] = {}
    layers = _LOSS - 25
    for loss, signed, defects, kinds, singles, _ in ordinary:
        key = defects, kinds
        if key not in grids:
            grids[key] = bytearray(layers * span)
        grid = grids[key]
        i = loss * span + signed - low
        grid[i] = max(grid[i], singles + 1)
    for grid in grids.values():
        for loss in range(layers):
            for signed in range(span):
                pos = loss * span + signed
                if signed:
                    grid[pos] = max(grid[pos], grid[pos - 1])
                if loss:
                    grid[pos] = max(grid[pos], grid[pos - span])
    keys = sorted(grids, reverse=True)

    def lookup(grid, loss, limit):
        if loss < 0 or limit < low:
            return 0
        return grid[loss * span + min(limit, high) - low]

    @cache
    def frontier(loss, limit):
        best = [0] * 17
        result = []
        for defects, kinds in keys:
            grid = grids[defects, kinds]
            count = max(lookup(grid, loss, limit - 1), lookup(grid, loss - 2, limit))
            if count > best[kinds]:
                result.append((defects, kinds, count - 1))
                for k in range(kinds + 1):
                    best[k] = max(best[k], count)
        return tuple(result)

    return frontier


def _marked_widths():
    frontier = _ordinary_frontiers()
    choices = set()
    for loss, balance, hidden2, hidden3, hidden4, three, four, five in _combine_marks():
        for dirty, kinds, singles in frontier(_LOSS - loss, -balance):
            total = dirty + three + four + five
            h2 = min(16, 2 + kinds + hidden2)
            if five:
                # With one height-five shortcut, the gross width bound
                # suffices even when its discarded labels are all new.
                cap = _coarse(
                    min(32, total + 2),
                    min(64, 2 + dirty + three + four + hidden4),
                    min(64, 2 + dirty + three + hidden3),
                    h2,
                )
                assert cap <= _TARGET, (dirty, kinds, three, four, five, cap)
            else:
                choices.add((dirty, total, h2, singles, three, hidden3, four))
    return choices


def _check_shortcuts() -> None:
    remaining: dict[tuple[_Widths, int], int] = {}
    for dirty, total, h2, single, three, hidden, four in _marked_widths():
        for h4 in range(1, min(64, total + 2) + 1):
            doubles = min((dirty - single) // 2, total - h4 + 2)
            h3_cap = min(2 * h4, 2 + three + hidden + single + doubles)
            if _coarse(min(32, total + 2), h4, h3_cap, h2) <= _TARGET:
                continue
            head = _FULL_PREFIX + _priced_stage(32, h4, total)
            for h3 in range(1, h3_cap + 1):
                extra = max(0, h3 - 2 - three - hidden - single)
                # A marked parent gets both child slots. A pure equal
                # pair uses neither dirty slot, so this allowance also
                # covers the extra pure parent in the repeat discount.
                q3 = total + four - extra
                q2 = dirty + 2 * three + 4 * four
                gross = (
                    head
                    + _priced_stage(h4, h3, q3)
                    + _priced_stage(h3, h2, q2)
                    + _caballo_stage(h2, 4)
                )
                if gross > _TARGET:
                    assert not four, (h4, h3, h2, dirty, three, four, gross)
                    assert three in (1, 2), (h4, h3, h2, dirty, three, gross)
                    key = (h4, h3, h2, total), three
                    remaining[key] = min(remaining.get(key, total), extra)
    for (widths, marks), extra in remaining.items():
        assert _ranked_bound(widths, {(extra, 0)}, marks=marks) <= _TARGET, (
            widths,
            marks,
        )


def check_ten_input_size_ceiling() -> None:
    """Exclude every larger signed tree using the corresponding shared layout."""
    assert _LOSS == 171
    _check_shortcuts()
    _check_ordinary()
