"""Named witnesses for Retrograde workspace."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Preserve a full branch at each new level and reverse on row zero."""
    if n == 1:
        return ("10",)
    first, second = "1110", "1011"
    for _ in range(n - 2):
        first, second = first + second, second + first
    if n not in (5, 6, 7, 8, 9):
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
    if n == 9:
        sparse = ("0001", "0010", "0100", "1000")
        clean = constant_right + constant_left
        # Register all but one pair of a singleton and a maximal quartet.
        head = (
            "".join(defect + block for block in clean for defect in sparse)[:-8]
            + blocks[0]
        )
        tail = "".join(
            block + blocks[index ^ mask]
            for mask in range(4, 7)
            for index, block in enumerate(blocks)
        )
        return (first, head + tail)
    high = len(blocks) - 1
    if n == 8:
        sparse = ("0001", "0010", "0100", "1000")
        # Register each defect immediately before its clean counterpart.
        head = "".join(
            defect + block[4:] + block
            for defect, block in zip(sparse, blocks[:4], strict=True)
        ) + "".join(blocks[4:])
        # Spend the expensive target indices on the repeated pairs.
        runner_up, upper = blocks[-2:]
        middle = "".join(
            upper + blocks[partner] + blocks[partner] + upper
            for partner in range(high - 2, 0, -1)
            if partner != high ^ 3
        )
        # Only one direction of the two highest motifs is unused.
        tail = upper + runner_up + middle + runner_up + blocks[high ^ 3]
        return (first, head + tail)
    # Repeat the highest registered motif beside descending partners. Flipping
    # both polarity bits is its reversal, so omit that partner.
    tail = "".join(
        blocks[high] + blocks[partner]
        for partner in range(high - 1, 1, -1)
        if partner != high ^ 3
    )
    # Replace the last height-two motif with the next cheaper branch.
    return (first, "".join(blocks) + tail[:-4] + "0001")
