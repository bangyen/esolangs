"""Price nine-input Caballo trees above the 4,113-character witness."""

from collections.abc import Callable
from functools import cache
from itertools import combinations, pairwise, permutations, product

from esolangs.languages.caballo.generator import _tree

from .test_boolean_caballo import (
    _caballo_ranked_stage,
    _caballo_stage,
)

_TARGET = 4_113
_LOSS = 117
_COST = (21, 17, 12, 18, 12, 18, 0, 6, 7, 0, 13, 1, 13, 6, 1, 19)
_TILES = tuple(tile for tile, cost in enumerate(_COST) if cost)
_BALANCE = tuple(tile.bit_count() - 2 for tile in range(16))
_CLEAN = {4: {"0110", "1001"}, 8: {"01101001", "10010110"}}

# The final four h1 labels can contain at most four ones. The fixed
# final band costs 91 characters at that width, plus the leading q.
_LEAD = 96 + sum(_caballo_stage(a, b) for a, b in pairwise((1, 2, 4, 8, 16)))


def _ordinary_profiles(limit: int, balance_cap: int, *, skip_zero: bool = False):
    tiles = _TILES[1:] if skip_zero else _TILES
    pool = sorted((_BALANCE[tile], _COST[tile]) for tile in tiles)
    cases = {(0, 0, 0, 0, 0, 0)}
    for delta, cost in pool:
        cases = {
            (
                loss + k * cost,
                balance + k * delta,
                defects + k,
                types + bool(k),
                singles + min(k, 4),
                max(dominant, k - 4),
            )
            for loss, balance, defects, types, singles, dominant in cases
            for k in range(1 + (limit - loss) // cost)
            if delta <= 0 or balance + k * delta <= balance_cap
        }
    return cases


@cache
def _coarse(h4, h3, h2):
    widths = (1, 2, 4, 8, 16, h4, h3, h2, 4)
    return 96 + sum(_caballo_stage(a, b) for a, b in pairwise(widths))


@cache
def _ranked_prices(
    m,
    u,
    refs,
    expected_clean,
    parent_clean=-1,
    first_parent=-1,
    *,
    ceiling: Callable[[int, int, int, int, int, int], int] | None = None,
):
    best = {}
    for clean in (expected_clean,):
        dirty = u - clean
        for pure in (
            (parent_clean,) if parent_clean >= 0 else range(3 if clean == 2 else 1)
        ):
            mixed = m - pure
            for q in (refs,):
                if not max(dirty, mixed) <= q <= 2 * mixed:
                    continue
                repeats = 2 * m - q - clean
                if repeats < 0:
                    continue
                doubles = q - mixed
                if clean == 0:
                    if not repeats:
                        best[-1] = max(
                            best.get(-1, 0), u * (u - 1) // 2 + (q - dirty) * (u - 1)
                        )
                    continue
                bcap = u - 1
                if pure and first_parent >= 0:
                    bcap = min(bcap, first_parent + min(doubles, first_parent) + 1)
                for a in range(min(u - 1, 2 * doubles + 1) + 1):
                    for b in range(a + 1, bcap + 1) if clean == 2 else (-1,):
                        late = doubles - a // 2
                        left = q - dirty
                        charge = 0
                        for rank in reversed(range(u)):
                            if rank in (a, b):
                                continue
                            count = min(
                                left, 2 * clean + (late if rank > a else doubles) - 1
                            )
                            charge += rank * count
                            left -= count
                        if left:
                            continue
                        if clean == 2:
                            low = max(0, max(0, b - 2 - 2 * doubles) + pure - 1)
                            if low > repeats:
                                continue
                            charge += low * a + (repeats - low) * b
                        else:
                            charge += repeats * a
                        price = u * (u - 1) // 2 + charge
                        if clean == 2 and not doubles:
                            # Charge the first companion before pricing
                            # the remaining distinct singleton pairs.
                            # A dirty label introduced before the pair
                            # registering the second clean label used the first one.
                            dirty_ranks = tuple(j for j in range(u) if j not in (a, b))
                            singles = [
                                amount
                                for j in dirty_ranks
                                for amount in (
                                    [j + a] + [j + b] * 2
                                    if j < b - 1
                                    else [j + a] * 2 + [j + b]
                                )
                            ]
                            early = sum(j < b - 1 for j in dirty_ranks)
                            coupled = (
                                sum(dirty_ranks)
                                + early * a
                                + (len(dirty_ranks) - early) * b
                                + pure * (a + b)
                                + sum(sorted(singles, reverse=True)[: q - dirty])
                            )
                            price = min(price, coupled)
                        if ceiling is not None and clean == 2:
                            capped = ceiling(m, u, q, pure, a, b)
                            if capped < 0:
                                continue
                            price = min(price, capped)
                        best[a] = max(best.get(a, 0), price)
    return tuple((a, 15 + 15 * m + m * m + price) for a, price in best.items())


@cache
def _extension(count, choices):
    costs = {0: 0}
    for _ in range(count):
        following = {}
        for balance, price in costs.items():
            for delta, cost in choices:
                key = balance + delta
                following[key] = min(following.get(key, 1000), price + cost)
        costs = following
    return costs


@cache
def _feasible(defects, kinds, maximum):
    options = []
    for palette in combinations(_TILES, kinds):
        base = sum(_COST[tile] for tile in palette)
        balance = sum(_BALANCE[tile] for tile in palette)
        if base + defects - kinds > maximum:
            continue
        choices = {}
        for tile in palette:
            sign = _BALANCE[tile]
            choices[sign] = min(choices.get(sign, 1000), _COST[tile])
        rest = _extension(defects - kinds, tuple(sorted(choices.items())))
        full = min(
            (price + base for delta, price in rest.items() if delta + balance <= 0),
            default=1000,
        )
        if full <= maximum:
            options.append((full, palette))
    return sorted(options)


@cache
def _populations(palette, defects, limit):
    """Enumerate only populations whose suffix can still fit mass and loss."""

    def walk(index, left, cost, balance, counts):
        if index == len(palette):
            if left == 0 and cost <= limit and balance <= 0:
                yield counts
            return
        suffix = palette[index:]
        floor_cost = sum(_COST[x] for x in suffix)
        floor_balance = sum(_BALANCE[x] for x in suffix)
        choices = tuple(
            sorted(
                {
                    _BALANCE[x]: min(
                        _COST[y] for y in suffix if _BALANCE[y] == _BALANCE[x]
                    )
                    for x in suffix
                }.items()
            )
        )
        extra = left - len(suffix)
        if extra < 0 or not any(
            cost + floor_cost + price <= limit and balance + floor_balance + delta <= 0
            for delta, price in _extension(extra, choices).items()
        ):
            return
        tile = palette[index]
        for count in range(1, extra + 2):
            yield from walk(
                index + 1,
                left - count,
                cost + count * _COST[tile],
                balance + count * _BALANCE[tile],
                (*counts, count),
            )

    return tuple(walk(0, defects, 0, 0, ()))


@cache
def _palette_caps(defects, kinds, clean, doubles, limit=_LOSS):
    """Price the actual dirty populations and the complete h2 alphabet."""
    clean_tiles = ((), ((6,), (9,)), ((6, 9),))[clean]
    if not clean:
        clean_tiles = ((),)
    choices = {}
    for _, palette in _feasible(defects, kinds, limit):
        for caps in _populations(palette, defects, limit):
            repeat = tuple(
                sorted(
                    (min(k - 1, 2 * clean + doubles - 1) for k in caps), reverse=True
                )
            )
            for pure in clean_tiles:
                refs = [0] * 4
                for tile in (*pure, *palette):
                    a, b = divmod(tile, 4)
                    refs[a] += 1
                    refs[b] += 1
                price = sum(
                    rank * count
                    for rank, count in enumerate(sorted(x for x in refs if x))
                )
                choices[repeat] = max(choices.get(repeat, 0), price)
    return tuple(choices.items())


def _repeated(ranks, caps, count):
    price = 0
    for rank, capacity in zip(ranks, caps, strict=True):
        take = min(count, capacity)
        price += rank * take
        count -= take
    return price if not count else -1


@cache
def _singleton_joint(defects, dirty, q, clean, a, b, limit=_LOSS):
    best = -1
    needed = q - dirty
    u = dirty + 2
    ranks = tuple(j for j in range(u) if j not in (a, b))
    early = sum(j < b - 1 for j in ranks)
    base = sum(ranks) + early * a + (dirty - early) * b + clean * (a + b)
    for _, palette in _feasible(defects, dirty, limit):
        populations = {
            tuple(min(3, count - 1) for count in counts)
            for counts in _populations(palette, defects, limit)
        }
        for order in permutations(range(dirty)):
            for first, second in ((6, 9), (9, 6)):
                words = iter(palette[index] for index in order)
                labels = [
                    first if j == a else second if j == b else next(words)
                    for j in range(u)
                ]
                targets = [part for tile in labels for part in divmod(tile, 4)]
                indices = {
                    part: rank for rank, part in enumerate(dict.fromkeys(targets))
                }
                terminal = sum(indices[part] for part in targets)
                for limits in populations:
                    weights = []
                    for place, j in zip(order, ranks, strict=True):
                        if j < b - 1:
                            prices = (j + b, j + b, j + a)
                        else:
                            prices = (j + b, j + a, j + a)
                        weights.extend(prices[: limits[place]])
                    if len(weights) >= needed:
                        best = max(
                            best,
                            base
                            + terminal
                            + sum(sorted(weights, reverse=True)[:needed]),
                        )
    return best


@cache
def _saturated_double_joint(defects, dirty, q, clean, a, b, doubles, limit=_LOSS):
    # The paid populations limit the number of singleton pair shapes.
    # Once all those shapes are needed, only leftover tiles can double.
    best = -1
    singles = q - 2 * doubles
    ranks = tuple(j for j in range(dirty + 2) if j not in (a, b))
    for _, palette in _feasible(defects, dirty, limit):
        shapes = []
        for population in _populations(palette, defects, limit):
            counts = tuple(min(4, x) for x in population)
            if sum(counts) > singles:
                return None
            if sum(counts) < singles:
                continue
            spare = tuple(i for i, count in enumerate(population) if count > 4)
            pairs = [
                (left, right) for left in spare for right in spare if left != right
            ]
            for chosen in combinations(pairs, doubles):
                placed = tuple(
                    sum(pair.count(i) for pair in chosen) for i in range(dirty)
                )
                if (
                    all(
                        used <= available - single
                        for used, available, single in zip(
                            placed, population, counts, strict=True
                        )
                    )
                    and (counts, placed) not in shapes
                ):
                    shapes.append((counts, placed))
        if not shapes:
            continue
        for order in permutations(range(dirty)):
            for p0, p1 in ((6, 9), (9, 6)):
                words = iter(palette[index] for index in order)
                labels = tuple(
                    p0 if j == a else p1 if j == b else next(words)
                    for j in range(dirty + 2)
                )
                targets = [part for tile in labels for part in divmod(tile, 4)]
                indices = {
                    part: rank for rank, part in enumerate(dict.fromkeys(targets))
                }
                terminal = sum(indices[part] for part in targets)
                by_tile = dict(zip(order, ranks, strict=True))
                for counts, placed in shapes:
                    double_cost = sum(
                        by_tile[i] * count for i, count in enumerate(placed)
                    )
                    # Fill both orientations with each clean companion for
                    # a four-singleton tile. A singleton rare tile before
                    # the second clean label can only use the first one.
                    value = terminal + clean * (a + b) + double_cost
                    for j, count in zip(ranks, (counts[i] for i in order), strict=True):
                        if count == 4:
                            value += 4 * j + 2 * (a + b)
                        else:
                            # Relax the mixture when only part of a type's
                            # singleton capacity is available.
                            value += (
                                count * j + min(2, count) * b + max(0, count - 2) * a
                            )
                            if j < b - 1:
                                value += a - b
                    best = max(best, value)
    return best


@cache
def _tail_price(m, clean, first, cap, budget, defects, *, joint: bool, limit=_LOSS):
    best = 0
    for u in range(1, min(2 * m, cap) + 1):
        fixed = 15 + 15 * m + m * m + u * (u - 1) // 2 + 15 + 15 * u + u * u
        for e in (2,) if clean else range(min(2, u) + 1):
            if u < e:
                continue
            dirty = u - e
            for q in range(max(dirty, m - clean), min(budget, 2 * (m - clean)) + 1):
                double = q - (m - clean)
                clean_repeats = 2 * m - q - e
                if clean_repeats < 0:
                    continue
                caps = _palette_caps(defects, dirty, e, double, limit)
                if not caps:
                    continue
                a_cap = min(u - 1, 2 * double + 1)
                b_cap = (
                    u - 1 if not clean else min(u - 1, first + min(double, first) + 1)
                )
                a_values = range(a_cap + 1) if e else (-1,)
                for a in a_values:
                    for b in range(a + 1, b_cap + 1) if e == 2 else (-1,):
                        if not e and clean_repeats:
                            continue
                        low = 0
                        if e == 2:
                            low = max(
                                0,
                                clean - 1,
                                b - 3 - 2 * double + clean,
                                clean_repeats - (2 * dirty + clean - 1),
                            )
                            if low > clean_repeats:
                                continue
                        ranks = tuple(
                            j for j in range(u - 1, -1, -1) if j not in (a, b)
                        )
                        weighted = (
                            low * a + (clean_repeats - low) * b
                            if e == 2
                            else clean_repeats * max(0, a)
                        )
                        branch = -1
                        for limits, last in caps:
                            charge = _repeated(ranks, limits, q - dirty)
                            if charge >= 0:
                                branch = max(branch, fixed + charge + weighted + last)
                        if joint and e == 2 and not double and branch >= 0:
                            tight = _singleton_joint(
                                defects, dirty, q, clean, a, b, limit
                            )
                            if tight < 0:
                                continue
                            branch = min(branch, fixed - u * (u - 1) // 2 + tight)
                        if joint and e == 2 and double and branch >= 0:
                            tight = _saturated_double_joint(
                                defects, dirty, q, clean, a, b, double, limit
                            )
                            if tight is not None:
                                if tight < 0:
                                    continue
                                branch = min(branch, fixed - u * (u - 1) // 2 + tight)
                        best = max(best, branch)
    return best


@cache
def _prefix_choices(width, clean, budget):
    scores = {}
    for parent in range((width + 1) // 2, 17):
        for refs in range(max(width - clean, parent - 2), min(budget, 2 * parent) + 1):
            for first, price in _ranked_prices(parent, width, refs, clean):
                scores[first] = max(scores.get(first, 0), price)
    return tuple(scores.items())


def _shortcut_profiles(height: int):
    width = 1 << (height - 1)
    zero = "0" * width
    gross = 33 * (1 << (height - 2)) - 12
    candidates = set()
    for bits in product("01", repeat=width):
        half = "".join(bits)
        candidates.update((half + half, zero + half, half + zero))
    catalogue = set()
    for table in candidates:
        cost = gross - (len(_tree(table, height)) if "1" in table else 0)
        balance = table.count("1") - width
        if cost <= _LOSS:
            below = tuple(
                len(
                    {table[i : i + size] for i in range(0, len(table), size)}
                    - _CLEAN[size]
                )
                for size in (4, 8)
                if size < len(table)
            )
            catalogue.add((cost, balance, below))
    return sorted(catalogue)


def _width_profiles(ordinary, loss: int, balance: int, hidden: int, marks: int):
    """Keep the least dominant overuse for equivalent width budgets."""
    shapes = {}
    for spent, signed, defects, kinds, singletons, dominant in ordinary:
        limit = _LOSS if balance + signed < 0 else _LOSS - 2
        if balance + signed <= 0 and loss + spent <= limit:
            key = defects, min(16, 2 + kinds + hidden), singletons
            shapes[key] = min(shapes.get(key, 128), dominant)
    widths = {}
    for (defects, h2, singletons), dominant in shapes.items():
        total = defects + marks
        for h4 in range(1, min(32, total + 2) + 1):
            doubles = min((defects - singletons) // 2, total - h4 + 2)
            h3_cap = 2 + marks + min(singletons + doubles, defects - dominant)
            if _coarse(h4, h3_cap, h2) <= _TARGET:
                continue
            for h3 in range(1, min(h3_cap, 2 * h4) + 1):
                refs = total - max(0, h3 - 2 - marks - singletons)
                if refs < max(h4 - 2, h3 - 2) or _coarse(h4, h3, h2) <= _TARGET:
                    continue
                key = h4, h3, h2, total
                widths[key] = max(widths.get(key, 0), refs)
    return widths


def _full_tree_price(
    h4: int, h3: int, h2: int, defects: int, refs: int, *, joint: bool
) -> int:
    prefix = _LEAD + _caballo_ranked_stage(16, h4, refs)
    ceiling = (
        prefix
        + _caballo_ranked_stage(h4, h3, refs)
        + _caballo_ranked_stage(h3, h2, defects)
        + _caballo_stage(h2, 4)
    )
    if ceiling <= _TARGET:
        return ceiling
    best = 0
    for clean in range(min(h3, 2) + 1):
        for q in range(max(h4 - (2 if clean == 2 else 0), h3 - clean), refs + 1):
            h2_refs = defects - (q - (h3 - clean))
            if h2_refs < h3 - clean:
                continue
            h4_price = max(
                (cost for _, cost in _ranked_prices(h4, h3, q, clean)), default=0
            )
            quick = (
                prefix
                + h4_price
                + _caballo_ranked_stage(h3, h2, h2_refs)
                + _caballo_stage(h2, 4)
            )
            if quick <= _TARGET:
                best = max(best, quick)
                continue
            for clean4 in range(3 if clean == 2 else 1):
                dirty4 = h4 - clean4
                for first4, before in _prefix_choices(h4, clean4, defects - q + dirty4):
                    for first3, middle in _ranked_prices(
                        h4, h3, q, clean, clean4, first4
                    ):
                        after = _tail_price(
                            h3, clean, first3, h2, h2_refs, defects, joint=joint
                        )
                        best = max(best, _LEAD + before + middle + after)
    return best


def _check_shortcuts() -> None:
    # A height-five shortcut already exceeds the loss budget. Multiple
    # lower shortcuts are charged at their disjoint topmost occurrences.
    assert _LOSS < 33 * (1 << 2) - 7
    at_three = _shortcut_profiles(3)
    at_four = _shortcut_profiles(4)
    classes = [
        (loss, delta, int(h == 3), int(h == 4), below[0], below[1] if h == 4 else 0)
        for h, profiles in ((3, at_three), (4, at_four))
        for loss, delta, below in profiles
    ]
    assert min(loss for loss, _, _ in at_three) == 26
    assert min(loss for loss, _, _ in at_four) == 59
    wave = {(0, 0, 0, 0, 0, 0)}
    marked = set()
    for _ in range(_LOSS // 26):
        wave = {
            (
                loss + cost,
                bal + delta,
                h3 + mark3,
                h4 + mark4,
                hidden2 + below2,
                hidden3 + below3,
            )
            for loss, bal, h3, h4, hidden2, hidden3 in wave
            for cost, delta, mark3, mark4, below2, below3 in classes
            if loss + cost <= _LOSS
        }
        marked.update(wave)

    ordinary = _ordinary_profiles(_LOSS, 16)

    @cache
    def palette_widths(loss: int, balance: int):
        widths = {}
        for spent, signed, defects, kinds, _, _ in ordinary:
            if spent <= loss and signed <= balance:
                widths[defects] = max(widths.get(defects, 0), kinds)
        return tuple(widths.items())

    for loss, balance, mark3, mark4, hidden2, hidden3 in marked:
        if mark3 == 1 and not mark4:
            continue
        for defects, kinds in palette_widths(_LOSS - loss, -balance):
            h2 = min(16, 2 + kinds + hidden2)
            total = defects + mark3 + mark4
            h4 = min(32, 2 + total)
            h3 = min(64, 2 + defects + mark3 + hidden3)
            if not mark4 and mark3 == 2:
                singletons = min(defects, 4 * kinds)
                for width in range(1, h4 + 1):
                    doubles = min((defects - singletons) // 2, total - width + 2)
                    child = 2 + mark3 + singletons + doubles
                    price = (
                        _LEAD
                        + _caballo_ranked_stage(16, width, total)
                        + _caballo_ranked_stage(width, child, total)
                        + _caballo_stage(child, h2)
                        + _caballo_stage(h2, 4)
                    )
                    assert price <= _TARGET
            else:
                assert _coarse(h4, h3, h2) <= _TARGET

    ordinary = _ordinary_profiles(_LOSS - 26, 4, skip_zero=True)
    for loss, balance, (hidden,) in at_three:
        for (h4, h3, h2, _), refs in _width_profiles(
            ordinary, loss, balance, hidden, 1
        ).items():
            price = (
                _LEAD
                + _caballo_ranked_stage(16, h4, refs)
                + _caballo_ranked_stage(h4, h3, refs)
                + _caballo_stage(h3, h2)
                + _caballo_stage(h2, 4)
            )
            assert price <= _TARGET


def check_nine_input_size_ceiling() -> None:
    """Exclude every signed tree with source longer than the witness."""
    assert (
        tuple(21 - (len(_tree(f"{tile:04b}", 2)) if tile else 0) for tile in range(16))
        == _COST
    )
    # A strict-minority tree gains two wrapper characters. Balanced
    # trees keep the shorter wrapper and get two fewer loss units.
    gross = 33 * (1 << 7) - 12 + 9 + 10
    assert gross - _TARGET - 1 == _LOSS
    _check_shortcuts()
    profiles = _width_profiles(_ordinary_profiles(_LOSS, 0), 0, 0, 0, 0)
    for (h4, h3, h2, defects), refs in profiles.items():
        args = h4, h3, h2, defects, refs
        if _full_tree_price(*args, joint=False) > _TARGET:
            assert _full_tree_price(*args, joint=True) <= _TARGET, args
