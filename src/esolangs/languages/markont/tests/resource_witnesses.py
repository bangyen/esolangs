"""Ordered child pairs attaining the sweep and emitted-size bounds."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from itertools import islice, pairwise, product

from esolangs.languages.markont.proof_formulas import level_caps, name_width


def _pairs(widths: list[int], probe: int, internal: int) -> Iterator[tuple[int, int]]:
    groups: dict[int, list[int]] = defaultdict(list)
    for index, width in enumerate(widths):
        groups[width].append(index)
    prices: dict[int, list[Iterable[tuple[int, int]]]] = defaultdict(list)
    for left, indices in groups.items():
        prices[35 + 2 * probe + left].append(product((-1,), indices))
        prices[34 + 2 * probe + left].append(product(indices, (-1,)))
        prices[23 + 2 * left].append(zip(indices, indices, strict=True))
        for right, others in groups.items():
            distinct = ((i, j) for i, j in product(indices, others) if i != j)
            prices[46 + 2 * probe + left + right].append(distinct)
    for price in sorted(prices, reverse=True):
        for pairs in prices[price]:
            for pair in pairs:
                if pair != (internal, internal):
                    yield pair


def _cover(first: int, end: int) -> list[tuple[int, int]]:
    """Introduce a run of names in order, repeating one if the run is odd."""
    if end - first < 2:
        return []
    return [(i, i + 1 if i + 1 < end else i - 1) for i in range(first, end, 2)]


def _transition_cover(short: int, wide: int, parents: int) -> list[tuple[int, int]]:
    """Cover shorter names while reserving enough slots for wide-wide pairs."""
    supply = wide * (wide - 1)
    # Each singleton uses the positive leaf, whose rank is independent
    # of its first use. The remaining short names occur in disjoint pairs.
    singles = min(short, max(short % 2, 2 * (parents - supply) - short))
    leaf = short + wide - 1
    return [
        *((i, leaf) for i in range(singles)),
        *_cover(singles, short),
        *_cover(short, leaf + 1),
    ]


def _size_table(n: int) -> str:
    """Fill each layer, introduce every child, then favor the widest names."""
    caps = level_caps(n)
    starts = [n + 2]
    for parents in caps[:-1]:
        starts.append(starts[-1] + parents)
    # Leaf names follow all internal names, in order of their levels.
    leaf_rank = starts[-1] + sum(c < 2 * p for p, c in pairwise(caps))
    blocks: list[str] = []
    for depth in reversed(range(n)):
        parents, internal = caps[depth : depth + 2]
        leaf = internal < 2 * parents
        zero = "0" * (1 << (n - depth - 1))
        children = [*blocks, *(["1" * len(zero)] if leaf else [])]
        count = len(children)
        cover = _cover(0, count)
        leaf_rank -= leaf
        if leaf:
            widest = name_width(leaf_rank)
            widths = [name_width(starts[depth + 1] + i) for i in range(internal)]
            widths.append(widest)
            if n >= 6 and parents < (internal + 2) ** 2 - 2:
                short = sum(w < widest for w in widths)
                cover = _transition_cover(short, count - short, parents)
            used = set(cover)
            remaining = (
                p
                for p in _pairs(widths, name_width(depth + 1), internal)
                if p not in used
            )
            cover.extend(islice(remaining, parents - len(cover)))
        children.append(zero)  # Zero edges use index -1.
        blocks = [children[i] + children[j] for i, j in cover]
    return blocks[0]


# n=6: annealed table ships 4234, the corrected S(6) (32 restarts
# saturate at 4234; the old 4238 priced an unrealizable sweep).
_SIZE_MAX_N6 = "1111101001010100100010111101000100100011011011111100011111101001"


def _joint_max_n12() -> str:
    """Attain the joint pairs+sweep bound at n=12 (ships 94529 = S(12)).

    At the transition level the separate ceilings overcount: the
    distinct-pair deficit counts each short child once, but the sweep
    maximum needs every child on both sides, i.e. twice. The joint
    ceiling is 24159, attained when the two doubled vertices (the one
    in-degree-2 child and the one out-degree-2 child) are both wide.
    Build it as one 255-cycle over the level-9 children plus the chord
    (v_200, v_210): every child has in/out degree 1 from the cycle, the
    chord doubles v_200 out and v_210 in. Order the pairs so the first
    63 introduce the 126 short children (a matching); v_200 and v_210
    first appear later, so they are wide. Children are the 254
    nonconstant 8-bit masks in numeric order, leaf last.
    """
    verts = [f"{i:08b}" for i in range(1, 255)] + ["11111111"]
    edges = [(i, (i + 1) % 255) for i in range(255)]
    edges.append((200, 210))
    first = [(2 * j, 2 * j + 1) for j in range(63)]
    order = first + [e for e in edges if e not in set(first)]
    return "".join(verts[a] + verts[b] for a, b in order)


def route_table(n: int, k: int) -> str:
    """Attain route_bound(n, k) on interval route k (another route may ship).

    The heaviest distinct chunks run once each in first-appearance order;
    with one-letter names only, zero chunks fill every other run, else the
    two widest-named chunks alternate.
    """
    from itertools import combinations

    from esolangs.languages.markont.proof_formulas import name_width

    columns, runs = 1 << k, 1 << (n - k)
    count = min(runs, (1 << columns) - 1)
    # Clear the cheapest (one-letter) columns first, fewest clear bits first.
    order = sorted(range(columns), key=lambda r: name_width(4 + r))
    chosen: list[str] = []
    for zeros in range(1, columns):
        for clear in combinations(order, zeros):
            chosen.append("".join("0" if r in clear else "1" for r in range(columns)))
            if len(chosen) == count:
                break
        if len(chosen) == count:
            break
    else:
        chosen.append("1" * columns)
    widths = [name_width(4 + columns + i) for i in range(count)]
    if widths[-1] == 1:
        zero = "0" * columns
        seq = [part for chunk in chosen for part in (chunk, zero)]
        while len(seq) < runs:
            seq += seq
        return "".join(seq[:runs])
    seq = list(chosen)
    wide = [c for c, w in zip(chosen, widths, strict=True) if w == widths[-1]]
    a, b = wide[-1], wide[-2] if len(wide) > 1 else "0" * columns
    if seq[-1] == a:
        a, b = b, a
    while len(seq) < runs:
        seq.append(a)
        a, b = b, a
    return "".join(seq)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table attaining the worst command count."""
    finite = (
        "01",
        "0110",
        "01101011",
        "0110100000111101",
        "01101000001111010100101100011110",
    )
    if n <= len(finite):
        # The last holds n = 4's execution maximum.
        longest = ("1111101001011010",) if n == 4 else ()
        return finite[n - 1], _size_table(n), *longest
    k = 1
    while 1 << (k + 1) <= n - k - 1:
        k += 1
    width = 1 << k
    count = (1 << width) - 1
    pairs = 1 << (n - k - 1)
    first = count ^ (1 << (width - 2))

    def mask(index: int) -> str:
        return f"{1 + (first - 1 + index) % count:0{width}b}"

    shift = (count + 1) // 2 if pairs < count else 1
    execution = "".join(mask(i) + mask(i + shift + i // count) for i in range(pairs))
    if n == 6:
        return execution, _size_table(n), _SIZE_MAX_N6
    from esolangs.languages.markont.proof_formulas import route_bound

    routes = range(1, min(6, n))
    route = route_table(n, min(routes, key=lambda k: route_bound(n, k)))
    if n == 12:
        return execution, _size_table(n), _joint_max_n12(), route
    return execution, _size_table(n), route
