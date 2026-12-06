"""Named witnesses for Retrograde resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Preserve a full branch at each new level and reverse on row zero."""
    if n == 1:
        return ("10",)
    first, second = "1110", "1011"
    for _ in range(n - 2):
        first, second = first + second, second + first
    if n not in (5, 6, 7, 8, 9):
        if n == 10:
            # Hunt-best shipped 8666 (formula 9241): tree 8666, shared 8878.
            return (
                first,
                "1011111000010100011100101011100000100100110110001110101111010100111010111011100000100111010000101110000101111101011111101000111001000010000101111101011111010001100000100010111010001101110101110010101111100111011110001000111011100010100001111101001010001101011101000010011110001101111000100001100010111110110110110111000101110001100011101011100011011000001011010111111011011011000101110100101101111101001010111101010001000001011100011011001001001011110110111101010000011000000111101000110111100111111010111000001010001110001011101101101110000010011100011101001000101110001001111110101100011110010001110100101111010100011110000010100011011000100011011000111001001110111001110100110111010010110100101011000111100100101100010111111001110100100000010111001011010111001010110111110110001101001001000100011100100111100000100111010010111101110110111000011111100100101100011000110101111110001011100111111001110001100011100010111010000001111001001110100000101000101101000001111001000001111010111011111010110010011111011011100001111110",
            )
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
        clean = constant_left + constant_right
        _, middle, upper, last = clean
        # Register all target indices. Put the other two writes of index zero
        # on the near leaves of the shared route.
        head = [
            defect + block
            for defect, block in zip(sparse[1:] + sparse[:1], clean, strict=True)
        ]
        zero = sparse[1]
        head.extend((zero + last, last + zero))
        head.extend((sparse[3] + middle, sparse[0] + middle, sparse[0] + upper))
        head.extend(defect + last for defect in sparse[2:])
        head.extend(last + defect for defect in sparse if defect != zero)
        opening = [(index, index + 1) for index in range(0, len(blocks), 2)]
        # After registering the clean motifs, use the most expensive compatible
        # pairs first so the shared route does not shorten the tree.
        prices = [
            2 * target.bit_length() + target.bit_count()
            for target in range(len(head), len(head) + len(blocks))
        ]
        pairs = sorted(
            (
                (left, right)
                for left in range(len(blocks))
                for right in range(len(blocks))
                if left ^ right not in (0, 3) and (left, right) not in opening
            ),
            key=lambda pair: (prices[pair[0]] + prices[pair[1]], pair[0]),
            reverse=True,
        )
        slots = (1 << (n - 4)) - len(head) // 2
        tail = "".join(
            blocks[left] + blocks[right] for left, right in (opening + pairs)[:slots]
        )
        return (first, "".join(head) + tail)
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
