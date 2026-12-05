"""Named witnesses for Retrograde workspace."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Preserve a full branch at each new level and reverse on row zero."""
    if n == 1:
        return ("10",)
    first, second = "1110", "1011"
    for _ in range(n - 2):
        first, second = first + second, second + first
    if n not in (5, 6, 7, 8):
        return (first,)
    constant_right = ("0111", "1011")
    constant_left = ("1101", "1110")
    blocks = []
    for index in range(1 << (min(n, 6) - 3)):
        left, right = constant_right, constant_left
        if index & 4:
            left, right = right, left
        blocks.append(left[index & 1] + right[(index >> 1) & 1])
    if n <= 6:
        return (first, "".join(blocks))
    # Repeat the highest registered motif beside descending partners. Flipping
    # both polarity bits is its reversal, so omit that partner.
    high = len(blocks) - 1
    tail = "".join(
        blocks[high] + blocks[partner]
        for partner in range(high - 1, 1, -1)
        if partner != high ^ 3
    )
    if n == 8:
        motifs = blocks + [tail[i : i + 8] for i in range(0, len(tail), 8)]
        motifs += motifs[::-1]
        # Break the repeated height-four group without losing a branch.
        motifs[23] = blocks[4]
        table = list("".join(motifs))
        sparse = ("0001", "0010", "0100", "1000")
        # Keep six dispersed defects on full branches.
        for rank, group in enumerate((0, 8, 4, 12, 2, 10)):
            offset = (rank ^ (rank >> 1)) & 3
            start = 16 * group + 4 * offset
            table[start : start + 4] = sparse[rank & 3]
        return (first, "".join(table))
    # Replace the last height-two motif with the next cheaper branch.
    return (first, "".join(blocks) + tail[:-4] + "0001")
