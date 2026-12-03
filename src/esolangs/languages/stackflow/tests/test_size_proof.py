"""Price the cyclic witness by its symbol histogram beyond materializable sizes."""

from collections import Counter
from itertools import islice, pairwise, product

from esolangs.languages.stackflow.generator import _POOL, _diagram, stackflow
from esolangs.languages.stackflow.proof_formulas import (
    _finite_ceiling,
    _level_price_ceiling,
    _required_width,
    _rule_size,
    level_caps,
    size_terms,
)
from esolangs.languages.stackflow.tests.resource_witnesses import (
    _pairs,
    resource_tables,
)


def _witness_size(n: int) -> int:
    caps = level_caps(n)
    # The lower levels contain every nonconstant mask. Higher up, every
    # position is a distinct node with one definition and one incoming use.
    boundary = next(i for i, c in enumerate(caps) if c == 1 << (n - i - 1)) - 1
    masks, parents = caps[boundary : boundary + 2]
    upper = sum(caps[boundary + 1 :])
    counts = Counter({2: upper})
    rules = [2 * c for c in caps[:boundary]]
    rules += [2 * min(masks, parents), *caps[boundary + 1 :]]
    if parents >= masks:
        # Each complete shift covers both sides. The partial shift spells
        # consecutive residues 0..2r-1 modulo masks, hence floor/ceil counts.
        assert parents <= masks * masks
        uses, rem = divmod(2 * parents, masks)
        counts[2 + uses] += masks - rem
        counts[3 + uses] += rem
    else:
        # The half-cycle overlaps on its first two names. Each appears on
        # both stacks and has two incoming uses; all other names appear once.
        assert 2 * parents == masks + 2
        counts[4] += 2
        counts[2] += masks - 2

    for height, c in enumerate(caps[:boundary]):
        # Every ordered pair except the two constant masks occurs above.
        # A particular internal name appears c+2 times on each side.
        if height + 1 == boundary and parents < masks:
            # One copy of each pair, plus the repeated first shift pairs
            # (0,1) and (1,2): four additional uses across three names.
            uses = 2 + 2 * (c + 2)
            counts[uses] += c - 3
            counts[uses + 1] += 2
            counts[uses + 2] += 1
        else:
            counts[2 + 4 * (c + 2)] += c

    # At each width threshold, count every use beyond the shortest names
    # once more. All levels read their input and both leaves have both rules.
    size = 252 + 89 * n + 2 * (n + 3)
    size += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    size += 4 * (26 + len(str(n + 3)) + len(str(n + 4)))
    size += sum(r * (42 + len(str(h + 2))) for h, r in enumerate(rules, 1))
    capacity = threshold = len(_POOL)
    while threshold < sum(caps):
        skip = threshold
        for frequency in sorted(counts, reverse=True):
            covered = min(skip, counts[frequency])
            size += frequency * (counts[frequency] - covered)
            skip -= covered
        capacity *= len(_POOL)
        threshold += capacity
    return size


def test_cyclic_spelling_through_name_supply() -> None:
    supply = sum(len(_POOL) ** width for width in range(1, 64))
    assert sum(level_caps(414)) <= supply < sum(level_caps(415))
    for n in range(8, 415):
        witness = _witness_size(n)
        assert witness == size_terms(n, "")["S"], n
        if n <= 12:
            (table,) = resource_tables(n)
            assert len(stackflow(table)) == witness


def test_finite_name_ceiling_prices_copies_and_reads_together() -> None:
    supply = sum(len(_POOL) ** width for width in range(1, 64))
    n = supply + 1
    digits = len(str(supply + 4))
    # A singleton root, then pairs of swapped children, then a singleton
    # tail. Pair the first tail node with a constant on each side, and
    # alternate sides down the tail so that all four leaf rules occur.
    tail = 10**40 - 3
    k = (supply + tail + 1) // 2
    copies = 3 * supply - 2 * k - 1
    extra = sum((w - 1) * len(_POOL) ** w for w in range(1, 64))

    def digit_sum(end: int) -> int:
        return sum(end - 10**j + 1 for j in range(len(str(end))))

    witness = 252 + 4 * n + 4 * (26 + 2 * digits) + 85 * k + 2 * (k + 3)
    witness += 2 * (digit_sum(k + 4) - k - 4)
    # Rule counts by height: one up to tail-1, two at tail, four above,
    # then two and one at the top. Names missing uses from the six-use
    # baseline all fall in the longest-width band.
    witness += 42 * copies + 4 * (digit_sum(k + 2) - 2)
    witness -= 3 * (digit_sum(tail + 1) - 2) + 2 * len(str(tail + 2)) + 5 * digits
    witness += 6 * extra - (4 * tail + 11) * 62
    bound = size_terms(n, "")["S"]
    assert _finite_ceiling(n, supply, extra) - witness == 764
    assert bound == witness
    assert size_terms(k, "")["S"] == witness - 4 * (n - k)
    assert size_terms(n + 1, "")["S"] == bound + 4
    for loss in range(1, 7):
        # Dropping a read removes its four input characters and three
        # from the normalized price while both tail widths stay at 40.
        assert size_terms(k - loss, "")["S"] == size_terms(k, "")["S"] - 7 * loss
    assert size_terms(k - 7, "")["S"] <= size_terms(k - 6, "")["S"] - 4


def test_level_width_forces_single_definitions() -> None:
    for n in range(3, 10):
        parity = "".join(str(row.bit_count() % 2) for row in range(1 << n))
        for table in (parity, *resource_tables(n)):
            order, children = _diagram(table)
            definitions = {(table, 0)}
            for pair in children.values():
                definitions.update(
                    (node, side) for side, node in enumerate(pair) if node in children
                )
            supply = len(order)
            width = _required_width(n, supply)
            ceiling = 2 * (supply - width) + 1
            assert len(definitions) <= ceiling
            if table == parity:
                assert len(definitions) == ceiling


def test_clipped_cyclic_width_attains_the_copy_limit() -> None:
    # The nine-input case binds the bottom again after clipping the top.
    for n, supply in ((7, 36), (8, 63), (9, 100), (10, 180)):
        width = _required_width(n, supply)
        sizes = [min(cap, width) for cap in level_caps(n)]
        plateau = [i for i, count in enumerate(sizes) if count == width]
        for i in plateau[: sum(sizes) - supply]:
            sizes[i] -= 1
        table = _cyclic_table(sizes)
        nodes, kids = _diagram(table)
        definitions = {(table, 0)} | {
            (child, side)
            for pair in kids.values()
            for side, child in enumerate(pair)
            if child in kids
        }
        assert len(nodes) == supply
        assert len(definitions) == 2 * (supply - width) + 1


def _cyclic_table(
    sizes: list[int], interface: tuple[int, list[tuple[int, int]]] | None = None
) -> str:
    children = ["01", "10"]
    for i, (count, parents) in enumerate(pairwise(sizes)):
        if i and sizes[i - 1] == count and parents < count:
            # Spread the doubly defined prefix around the preceding cycle.
            children = children[::2] + children[1::2]
        rows = len(children[0])
        children.extend(("0" * rows, "1" * rows))
        pairs = (
            interface[1]
            if interface is not None and i == interface[0]
            else islice(_pairs(count, parents), parents)
        )
        children = [
            "".join(a + b for a, b in zip(children[left], children[right], strict=True))
            for left, right in pairs
        ]
    (table,) = children
    return table


def test_balanced_plateau_attains_spelling_ceiling() -> None:
    for parents in (16, 32, 64):
        top = [parents >> shift for shift in range(parents.bit_length())]
        for width in range(parents + 1, 2 * parents):
            sizes = [2, 14, width, width, width, *top]
            n = len(sizes)
            fixed = 252 + 89 * n + 2 * (n + 3)
            fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
            fixed += 4 * (26 + len(str(n + 3)) + len(str(n + 4)))
            assert len(stackflow(_cyclic_table(sizes))) == fixed + _rule_size(sizes)


def test_plateau_crosses_three_character_names() -> None:
    sizes = [2, 14, *([47] * 167), 32, 16, 8, 4, 2, 1]
    copies = [2 * min(c, p) for c, p in pairwise(sizes)] + [1]
    base = sum(r * (42 + len(str(h + 2))) for h, r in enumerate(copies, 1))
    # The shortest names cover 16 bottom names and 72 of the 7755 sixes.
    # At the next threshold the 96 longest names cover all twos and three fours.
    second = (7755 - 72) * 6 + 34 * 5 + 30 * 4 + 93 * 2
    third = 93 * 2 + 3 * 4
    assert _rule_size(sizes) == base + second + third


def test_first_capped_spelling() -> None:
    n = 415
    caps = level_caps(n)
    children, slots = caps[7:9]
    short = sum(88**width for width in range(1, 63))
    excess = sum(caps) - short - 88**63
    full = _rule_size(caps)
    caps[8] = slots - short
    threshold = _rule_size(caps)
    caps[8] = slots - excess
    rules = _rule_size(caps)
    assert 0 < short < excess < slots // 2
    assert threshold == rules
    assert full - 86 * (excess - short) < rules

    shifts, remainder = divmod(slots, children)
    # Exclude zero, half-turn, and both orientations of the partial shift.
    opposite = -(-excess // children)
    assert 0 < remainder < children
    assert 2 * opposite + 1 <= shifts < children - 4
    # Independent witness histogram: every mask below the interface is
    # fully covered; the balanced interface receives two mentions per edge.
    counts = Counter({2: sum(caps[9:]) + caps[8] - excess, 4: excess})
    for count in caps[:7]:
        counts[2 + 4 * (count + 2)] += count
    uses, extra = divmod(2 * slots, children)
    counts[2 + uses] += children - extra
    counts[3 + uses] += extra
    assert sum(counts.values()) == short + 88**63
    digits = 0
    capacity = 0
    for width in range(1, 63):
        capacity += 88**width
        skip = capacity
        for frequency, count in sorted(counts.items(), reverse=True):
            used = min(skip, count)
            digits += frequency * (count - used)
            skip -= used
    copies = [2 * min(c, p) for c, p in pairwise(caps)] + [1]
    assert rules == digits + sum(
        r * (42 + len(str(h + 2))) for h, r in enumerate(copies, 1)
    )
    fixed = 252 + 89 * n + 2 * (n + 3) + 4 * (26 + 2 * len(str(n + 4)))
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    assert size_terms(n, "")["S"] == fixed + rules


def test_compressed_reverse_pairs_attain_spelling() -> None:
    sizes = level_caps(10)
    sizes[2] -= 10
    shifts = (1, -1, 3, -3, 4, -4, 5, -5, 6)
    pairs = [(i, (i + shift) % 14) for shift in shifts for i in range(14)]
    pairs.extend([(0, 2), (1, 3)])
    removed = {(b, a) for a, b in pairs[:10]}
    table = _cyclic_table(sizes, (1, [pair for pair in pairs if pair not in removed]))
    assert len(stackflow(table)) == 13992
    assert _rule_size(sizes) + 1298 == 13992
    assert len(_diagram(table)[0]) == sum(sizes)


def test_width_threshold_price() -> None:
    # Every feasible five-input profile with 15 names fits the threshold
    # ceiling even if its levels trade width against read-stack digits.
    n, supply = 5, 15
    ceiling = _level_price_ceiling(n, supply)
    fixed = 252 + 89 * n + 2 * (n + 3) + 4 * (26 + 2)
    prices = [
        fixed + _rule_size(list(sizes))
        for sizes in product(*(range(1, cap + 1) for cap in level_caps(n)))
        if sum(sizes) <= supply
        and all(c <= 2 * p and p <= (c + 2) ** 2 - 2 for c, p in pairwise(sizes))
    ]
    assert max(prices) <= ceiling
    names = sum(88**width for width in range(1, 64))
    extra = sum((width - 1) * 88**width for width in range(1, 64))
    for n in (416, 500, 1000):
        threshold = _level_price_ceiling(n, names)
        assert threshold < _finite_ceiling(n, names, extra)
        assert size_terms(n, "")["S"] == threshold


def test_level_price_across_first_name_width_threshold() -> None:
    sizes = [2, 14, 26, 27, 16, 8, 4, 2, 1]
    # 16 bottom names occupy one-character slots. The remaining 84
    # names share 72 one-character slots and 12 two-character slots.
    ceiling = _level_price_ceiling(len(sizes), sum(sizes))
    assert len(stackflow(_cyclic_table(sizes))) == 7553
    assert ceiling == 7606


def _flat_plateau_rules(sizes: list[int], start: int, stop: int) -> int:
    """Price a cyclic plateau after omitting up to two leaf pairs."""
    width = sizes[start]
    doubles = 2 * sizes[stop] - width
    counts = Counter({2: sum(sizes[stop:]) + width - doubles, 4: doubles})
    # Spread the double definitions on alternate cycle edges at the
    # top transition; every further equal-width layer has six mentions.
    quotient, extra = divmod(2 * doubles, width)
    counts[4 + quotient] += width - extra
    counts[5 + quotient] += extra
    counts[6] += (stop - start - 2) * width
    children = sizes[start - 1]
    assert children <= width <= children**2
    quotient, extra = divmod(2 * width, children)
    counts[2 + 2 * quotient] += children - extra
    counts[4 + 2 * quotient] += extra
    for nodes in sizes[: start - 1]:
        counts[2 + 4 * (nodes + 2)] += nodes
    assert sum(counts.values()) == sum(sizes)

    copies = [2 * min(c, p) for c, p in pairwise(sizes)] + [1]
    rules = sum(r * (42 + len(str(h + 2))) for h, r in enumerate(copies, 1))
    threshold = 0
    for width in range(1, 63):
        threshold += 88**width
        if threshold >= sum(sizes):
            break
        skip = threshold
        for frequency, nodes in sorted(counts.items(), reverse=True):
            taken = min(skip, nodes)
            rules += (nodes - taken) * frequency
            skip -= taken
    return rules


def test_plateau_rounding_moves_leaf_pairs() -> None:
    sizes = [2, 12, 47, 47, 47, 32, 16, 8, 4, 2, 1]
    assert _flat_plateau_rules(sizes, 2, 5) + 1391 == len(
        stackflow(_cyclic_table(sizes))
    )
    supply = sum(88**i for i in range(1, 64))
    for n in (416, 418, 422, 428, 432, 440, 452, 478, 496):
        width = _required_width(n, supply)
        sizes = [min(cap, width) for cap in level_caps(n)]
        start = sizes.index(width)
        stop = start + sizes.count(width)
        excess = sum(sizes) - supply
        assert 0 < excess <= 2
        previous = sizes.copy()
        for i in range(start, start + excess):
            previous[i] -= 1
        sizes[start - 1] -= excess
        witness = _flat_plateau_rules(sizes, start, stop)
        assert witness == _rule_size(sizes)
        assert witness > _rule_size(previous)
        if n == 416:
            assert witness - _rule_size(previous) == 220


def test_peak_group_covers_both_width_regimes() -> None:
    # All 215 names fit with peak 72. Moving one name out of the full
    # two-input mask level makes the competing peak larger.
    ceiling = _level_price_ceiling(10, 215)
    for low, peak, expected in ((14, 72, 13900), (13, 73, 13814)):
        sizes = [2, low, peak, 64, 32, 16, 8, 4, 2, 1]
        assert len(stackflow(_cyclic_table(sizes))) == expected <= ceiling
    assert ceiling == 13900

    n = 416
    supply = sum(88**width for width in range(1, 64))
    width = _required_width(n, supply)
    sizes = [min(cap, width) for cap in level_caps(n)]
    sizes[7] -= sum(sizes) - supply
    fixed = 252 + 89 * n + 2 * (n + 3) + 4 * (26 + 2 * len(str(n + 4)))
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    witness = fixed + _flat_plateau_rules(sizes, 8, 11)
    gap = size_terms(n, "")["S"] - witness
    assert 0 <= gap * 10**87 < 426 * witness
