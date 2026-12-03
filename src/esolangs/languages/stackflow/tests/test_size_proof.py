"""Price the cyclic witness by its symbol histogram beyond materializable sizes."""

from collections import Counter
from itertools import islice, pairwise

from esolangs.languages.stackflow.generator import _POOL, _diagram, stackflow
from esolangs.languages.stackflow.proof_formulas import (
    _finite_ceiling,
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


def _cyclic_table(sizes: list[int]) -> str:
    children = ["01", "10"]
    for i, (count, parents) in enumerate(pairwise(sizes)):
        if i and sizes[i - 1] == count and parents < count:
            # Spread the doubly defined prefix around the preceding cycle.
            children = children[::2] + children[1::2]
        rows = len(children[0])
        children.extend(("0" * rows, "1" * rows))
        children = [
            "".join(a + b for a, b in zip(children[left], children[right], strict=True))
            for left, right in islice(_pairs(count, parents), parents)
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
