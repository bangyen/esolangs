"""Named witnesses for Monotonic Boolfuck resources."""

from functools import cache
from itertools import count

from tests.support.witness_tables import mod3_narrow, parity

_LATE_PARITY_DEFECTS = (19, 25, 31, 39, 48, 60, 75, 94, 117, 145, 181, 224)


def resource_tables(n: int) -> tuple[str, ...]:
    """Provide the inverted final pair on the root-zero witness row.

    Inverted parity is symmetric, so from n=3 it may count; the copy with
    row 1 flipped keeps the root-zero row on a tree.
    """
    inverted = parity(n).translate(str.maketrans("01", "10"))
    flipped = inverted[0] + ("1" if inverted[1] == "0" else "0") + inverted[2:]
    # The size witness: parity one row off in a 01 pair, never symmetric.
    plain = parity(n)
    row = (1 << n) - (2 if n % 2 else 3)
    worst = plain[:row] + ("1" if plain[row] == "0" else "0") + plain[row + 1 :]
    counted = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    witnesses = (inverted, flipped, worst, counted, mod3_narrow(n))
    if n == 6:
        patches = ((0, "0010"), (len(plain) // 2, "1011"))
    elif n == 7:
        # Cluster two defects early to put the shared indices at higher cost.
        patches = ((0, "0010"), (len(plain) // 8, "1110"), (len(plain) // 4, "1011"))
    elif n == 8:
        quarter = len(plain) // 4
        patches = (
            (0, "0010"),
            (quarter, "1110"),
            (2 * quarter, "1011"),
            (3 * quarter, "1000"),
            (quarter // 2, "0010"),
        )
    elif 9 <= n <= 12:
        return (*witnesses, _distinct_defects(plain, n))
    elif 13 <= n <= 24:
        return (*witnesses, _late_parity_witness(n))
    else:
        return witnesses
    table = list(plain)
    for offset, tile in patches:
        table[offset : offset + len(tile)] = tile
    return (*witnesses, "".join(table))


def _distinct_defects(table: str, n: int) -> str:
    """Spread distinct one-defect subtrees across bit-reversed groups."""
    motifs = ("0010", "1011", "1110", "1000")
    flip = str.maketrans("01", "10")
    output = list(table)
    height = 6 if n <= 10 else 7
    depth = n - height
    group_size = 1 << height
    defects = 2 * depth + 1 if n <= 10 else 3 * depth
    for index in range(defects):
        group = int(f"{index:0{depth}b}"[::-1], 2)
        subtree = motifs[index & 3]
        for height in range(2, group_size.bit_length() - 1):
            clean = parity(height)
            if n == 9:
                inverted = bool(index >> 2) ^ (height == 3)
                right = (index >> (height - 2)) & 1
            else:
                inverted = bool((index >> 3) & 1) if height == 2 else index != 0
                right = (index >> height) & 1
            if inverted:
                clean = clean.translate(flip)
            if right:
                subtree = clean + subtree
            else:
                subtree += clean
        start = group * group_size
        output[start : start + group_size] = subtree
    return "".join(output)


def _late_parity_witness(n: int) -> str:
    """Register the two parity states after most of the distinct defects."""
    type Node = tuple[str, int]
    defects = _LATE_PARITY_DEFECTS[n - 13]
    wide_depth = 5 + (n >= 15) + (n >= 18)
    parity_depth = min(5, wide_depth - 1)
    splits = (1, 2, 3, 7, min(14, defects - 14), min(28, defects - 28), defects - 56)
    if n >= 19:
        splits = (1, 2, 4, 8, 16, 32, defects - 64)
        parity_depth = 6
    if n >= 22:
        wide_depth = 8
        parity_depth = 7
        splits = (1, 2, 4, 8, 16, 32, 64, defects - 128)
    root = ("dirty", 0)
    current = [root]
    levels: list[dict[Node, tuple[Node, Node]]] = []
    for depth in range(n - 3):
        next_dirty = count()
        dirty_rank = 0
        first_parity = next(
            (i for i, (kind, _) in enumerate(current) if kind == "parity"),
            len(current),
        )
        pairs = {}
        for rank, node in enumerate(current):
            kind, value = node
            if kind == "parity":
                pairs[node] = (("parity", value), ("parity", 1 - value))
                continue
            d = dirty_rank
            dirty_rank += 1
            # Split the first dense groups into two dirty halves.
            # The remaining groups contribute one each to the wide band.
            if depth < wide_depth and d < splits[depth]:
                pair = (("dirty", next(next_dirty)), ("dirty", next(next_dirty)))
            elif depth < wide_depth:
                pair = (
                    ("dirty", next(next_dirty)),
                    (
                        "parity",
                        int(
                            depth == parity_depth
                            and d >= (111 if n == 24 else max(10, defects // 2))
                        ),
                    ),
                )
            elif n == 24 and depth == n - 5 and d >= 192:
                # Spend the fourth orientation after the first three companions.
                merged = 63 - d % 64
                pair = (("dirty", merged), ("parity", int(merged < first_parity)))
            elif n >= 19 and depth == n - 5 and d >= 64:
                # Merge to the 64 distinct singleton pairs at height four.
                merged = 63 - d % 64 if n >= 21 else d - 64
                pair = (("parity", int(d < 128)), ("dirty", merged))
            elif depth < n - 4 or d < 16:
                switch = 111 if n == 24 and depth == 8 else first_parity
                pair = (("dirty", d), ("parity", int(rank > switch)))
            elif d >= 48:
                pair = (("parity", 0), ("dirty", d - 48))
            elif d >= 32:
                repeat = d - 32
                pair = (("dirty", repeat), ("parity", int(repeat < first_parity)))
            else:
                # Reuse the last height-three motifs with the
                # parity companion on the other side.
                pair = (("parity", 1), ("dirty", d - (16 if n >= 15 else defects - 16)))
            pairs[node] = pair
        levels.append(pairs)
        current = list(
            dict.fromkeys(child for pair in pairs.values() for child in pair)
        )

    motifs = ("0010", "1011", "1110", "1000")
    dirty = tuple(
        tile
        for motif in motifs
        for clean in ("0110", "1001")
        for tile in (motif + clean, clean + motif)
    )
    flip = str.maketrans("01", "10")

    @cache
    def expand(depth: int, node: Node) -> str:
        kind, value = node
        if kind == "parity":
            clean = parity(n - depth)
            return clean.translate(flip) if value else clean
        if depth == len(levels):
            return dirty[value]
        left, right = levels[depth][node]
        return expand(depth + 1, left) + expand(depth + 1, right)

    return expand(0, root)
