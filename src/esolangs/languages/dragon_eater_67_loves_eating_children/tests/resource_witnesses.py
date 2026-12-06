"""Witnesses for !dragon!eater!67!loves!eating!children!'s resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity tests every level; the size witness maximizes every node.

    The worst last-level node is ``10`` (6 chars) beside ``00`` (2); above
    that, the two orders of the worst pair stay distinct at every level.
    """
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 1:
        return (parity, "10")
    a, b = "0010", "1000"
    clean = [(a, b)]
    for _ in range(n - 2):
        a, b = a + b, b + a
        clean.append((a, b))
    # Parity counts from n=5; row 2 flipped keeps it a tree.
    flipped = parity[:2] + str(1 - int(parity[2])) + parity[3:]
    witnesses = (parity, a, b, flipped)
    if n == 5:
        return (*witnesses, "1011" + a[4:])
    if n == 6:
        # Put one loss in each half, with distinct bottom motifs.
        half = len(a) // 2
        return (*witnesses, "1011" + a[4:half] + "1110" + a[half + 4 :])
    if n == 7:
        # Each height-four group gets a different one-loss subtree.
        tiles = []
        for prefix in range(8):
            index = int(f"{prefix:03b}"[::-1], 2)
            subtree = ("1011", "1110")[index & 1]
            for height, orientation in ((2, (index >> 2) & 1), (3, index & 1)):
                other = clean[height - 2][orientation]
                if (index >> (height - 1)) & 1:
                    subtree = other + subtree
                else:
                    subtree += other
            tiles.append(subtree)
        return (*witnesses, "".join(tiles))
    if n == 8:
        return (*witnesses, _eight_input_size())
    if n == 9:
        return (*witnesses, _nine_input_size())
    return witnesses


def _eight_input_size() -> str:
    """Register four dirty states before the first clean companion."""
    p, q = "1000", "0010"
    x, y, z = "1011", "1110", "1001"
    a, b = q + p, p + q
    motifs = [z + p, x + y, y + x]
    motifs.extend(
        left + right
        for tile in (x, y)
        for clean in (p, q)
        for left, right in ((tile, clean), (clean, tile))
    )
    groups = [motifs[0] + motifs[1], motifs[2] + motifs[3]]
    groups.extend(motif + a for motif in motifs[4:])
    groups.extend((a + b, b + a))
    groups.extend(
        [group for motif in reversed(motifs[-3:]) for group in (motif + b, b + motif)][
            :5
        ]
    )
    return "".join(groups)


def _nine_input_size() -> str:
    """Register the second clean motif after all dirty motifs."""
    p, q = "0010", "1000"
    x, y = "1011", "1110"
    a, b = p + q, q + p
    cheap = [
        left + right
        for tile in (x, y)
        for clean in (p, q)
        for left, right in ((tile, clean), (clean, tile))
    ]
    groups = ["1001" + p + "0110" + q]
    groups.extend(motif + a for motif in (x + y, y + x, *cheap))
    groups.extend((a + b, b + a))
    groups.extend(pair for motif in reversed(cheap) for pair in (motif + b, b + motif))
    groups.extend(a + motif for motif in reversed(cheap[-3:]))
    return "".join(groups)
