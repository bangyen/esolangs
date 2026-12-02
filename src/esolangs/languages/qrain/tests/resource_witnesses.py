"""Witness tables for Qrain's finite resource maxima."""

from collections import Counter
from itertools import permutations, product
from math import gcd


def _fourteen_input_size_table() -> str:
    """Pair octets by residual degree, using each direction at most once."""
    counts = {a + b: 63 for a, b in permutations("d69be8", 2)}
    counts["8d"] -= 29
    counts["de"] -= 3
    counts["d7"] = 63
    for digit in "69be":
        counts[digit + "7"] = 661 - sum(n for arc, n in counts.items() if digit in arc)
    pairs = []
    while any(counts.values()):
        first = max(counts, key=counts.__getitem__)
        degree = counts.pop(first)
        used: Counter[str] = Counter()
        for _ in range(degree):
            second = max(
                (arc for arc in counts if used[arc] < 2), key=counts.__getitem__
            )
            assert counts[second] > 0
            counts[second] -= 1
            pairs.append((second, first) if used[second] else (first, second))
            used[second] += 1
    start = next(i for i, pair in enumerate(pairs) if pair[0] == "d7")
    return "".join(
        f"{int(arc, 16):08b}" for pair in pairs[start:] + pairs[:start] for arc in pair
    )


def _fifteen_input_size_table() -> str:
    """Pair octets and place the selected sixteen-row repeat first."""
    counts = {a + b: 117 for a, b in permutations("6789be", 2)}
    counts.update(dict.fromkeys(("7d", "d6", "d9", "db", "ed"), 117))
    counts["d8"] = 1
    counts = dict(sorted(counts.items()))
    repeated = ("7d", "78")
    for arc in repeated:
        counts[arc] -= 2
    pairs = [repeated] * 2
    while any(counts.values()):
        first = max(counts, key=counts.__getitem__)
        used: Counter[str] = Counter()
        for _ in range(counts.pop(first)):
            second = max(
                (
                    arc
                    for arc in counts
                    if used[arc] < (2 if {first, arc} == set(repeated) else 4)
                ),
                key=counts.__getitem__,
            )
            assert counts[second] > 0
            counts[second] -= 1
            pair = first, second
            if used[second] >= 2 or pair == repeated:
                pair = second, first
            pairs.append(pair)
            used[second] += 1

    def permute(index: int) -> int:
        # Odd multipliers and right xor shifts permute the eleven-bit indices.
        index = (3 * index) & 2047
        index = ((index ^ (index >> 5)) * 0x5BD1) & 2047
        index = ((index ^ (index >> 7)) * 0x9E37) & 2047
        return index ^ (index >> 3)

    assert len(pairs) == 2048
    return "".join(
        f"{int(arc, 16):08b}" for i in range(len(pairs)) for arc in pairs[permute(i)]
    )


def _sixteen_input_size_table() -> str:
    """Double the octet counts while keeping the thirty-two-row blocks distinct."""
    table = _fifteen_input_size_table()
    blocks = [table[i : i + 16] for i in range(0, len(table), 16)]
    return "".join(a + b for a, b in zip(blocks, blocks[1:] + blocks[:1], strict=True))


def _seventeen_input_size_table() -> str:
    """Pair octets at multiplicity seven, then pair the resulting blocks once."""
    seed = _fifteen_input_size_table()
    octets = Counter(seed[i : i + 8] for i in range(0, len(seed), 8))
    degrees = {arc: 4 * count for arc, count in sorted(octets.items())}
    selected = f"{0x7D:08b}", f"{0x78:08b}"
    for arc in selected:
        degrees[arc] -= 7
    pairs = [selected] * 7
    while any(degrees.values()):
        left = max(degrees, key=degrees.__getitem__)
        used: Counter[str] = Counter()
        for _ in range(degrees.pop(left)):
            right = max(
                (
                    arc
                    for arc in degrees
                    if used[arc] < (7 if {left, arc} == set(selected) else 14)
                ),
                key=degrees.__getitem__,
            )
            assert degrees[right] > 0
            degrees[right] -= 1
            pair = left, right
            pairs.append(
                (right, left) if used[right] >= 7 or pair == selected else pair
            )
            used[right] += 1

    counts = dict(Counter("".join(pair) for pair in pairs))
    blocks: list[str] = []
    while counts:
        left = max(counts, key=counts.__getitem__) if blocks else "".join(selected)
        used.clear()
        for _ in range(counts.pop(left)):
            right = max(
                (word for word in counts if used[word] < 2), key=counts.__getitem__
            )
            assert counts[right] > 0
            blocks.extend((right, left) if used[right] else (left, right))
            used[right] += 1
            counts[right] -= 1
        counts = {word: count for word, count in counts.items() if count}
    return "".join(blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return maximizers for execution, workspace and source size."""
    large_witnesses = {
        14: _fourteen_input_size_table,
        15: _fifteen_input_size_table,
        16: _sixteen_input_size_table,
        17: _seventeen_input_size_table,
    }
    if n in large_witnesses:
        return (large_witnesses[n](),)
    if n in (12, 13):
        (table,) = resource_tables(n - 1)
        arcs = [table[i : i + 8] for i in range(0, len(table), 8)]
        first = arcs[0]
        arcs.sort(key=lambda arc: (arc != first, arc))
        # The coprime stride doubles each degree without duplicating a 16-row block.
        offset = len(arcs) // 32
        return (
            "".join(
                arc + arcs[((2 * offset + 1) * i + offset) % len(arcs)]
                for i, arc in enumerate(arcs)
            ),
        )
    if n == 11:
        arcs = ["".join(pair) for pair in permutations("d69be8", 2)]
        pairs = []
        strides = (s for s in range(1, len(arcs)) if gcd(s, len(arcs)) == 1)
        for j, step in enumerate(strides):
            pairs.append("d7")
            for i in range(len(arcs)):
                arc = arcs[(i * step + j) % len(arcs)]
                if (arc == "d8" and j < 4) or (arc == "de" and j == 0):
                    continue
                pairs.append(arc)
            pairs.append("69be"[j % 4] + "7")
            if j < 5:
                pairs.append("69bee"[j] + "7")
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 10:
        arcs = ["".join(pair) for pair in permutations("d69be8", 2)]
        pairs = []
        # Four coprime strides keep consecutive octets distinct across passes.
        for j, step in enumerate((1, 7, 11, 13)):
            pairs.append("d7")
            for i in range(len(arcs)):
                arc = arcs[(i * step + j) % len(arcs)]
                if arc != "d8" or j == 0:
                    pairs.append(arc)
            pairs.append("69be"[j] + "7")
            if j:
                pairs.append("87")
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 9:
        arcs = ["".join(pair) for pair in permutations("d69be8", 2)]
        # Reverse the second pass to keep adjacent pairs of octets distinct.
        pairs = ["d7", *arcs, "67", "97", "b7", "d7"]
        pairs.extend(pair for pair in reversed(arcs) if pair != "8d")
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 8:
        pairs = ["".join(pair) for pair in permutations("769be8", 2)]
        # Subdivide two edges through d, preserving all six original degrees.
        for i in (0, 6):
            a, b = pairs[i]
            pairs[i] = a + "d"
            pairs.append("d" + b)
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n in (6, 7):
        # Distinct octets keep every repeat at the four-row level. The
        # first of the tied most frequent blocks, d, becomes the definition.
        digits = "d69be"
        offsets = (1,) if n == 6 else (1, 2, 3)
        pairs = [
            a + digits[(i + offset) % len(digits)]
            for offset in offsets
            for i, a in enumerate(digits)
        ]
        if n == 6:
            pairs.extend(("6d", "b9", "e8"))
        else:
            a, b = pairs.pop()
            pairs.extend((a + "8", "8" + b))
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 4:
        return (
            "".join(
                str(int((not (c and d) if b else c or not d) if a else b ^ c ^ d))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return {
        1: ("01", "10"),
        2: ("1110", "1010", "1001"),
        3: ("11111110", "10111011", "10010110"),
        5: (f"{0xBE6E699B:032b}",),
    }.get(n, ())
