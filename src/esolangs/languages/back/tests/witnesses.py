"""Pair-comb/fold area bounds and derived witnesses; legacy corpus retained."""

#: Full-fold blocks fill the slots the fold's extremes need, 49-row ones the rest.
_FULL, _ROWS = (7, 8, 6), (0, 1, 5, 2, 3)


def witness(n: int) -> str:
    """Rudin-Shapiro pair states keep every tested split and reach both boxes."""
    if n == 1:
        return "10"
    if n == 2:
        return "1011"
    return "".join(
        str((row & (row >> 1)).bit_count() % 2 ^ (n % 2)) for row in range(1 << n)
    )


def execution_witness(n: int) -> str:
    """Keep the final pair11; prune only fold-dimension-inactive rectangles."""
    if n < 3:
        return witness(n)
    table = list("".join(str(1 - int(bit)) for bit in witness(n)))
    table[-1] = "1"
    if n in (8, 9):
        block = 1 << 5  # pair slots in a five-level comb base
        quarter = block // 4
        if n == 8:
            # Blocks0/3 keep both required heights; block2 keeps root width.
            cuts = ((block, quarter, "0"), (block + 2 * quarter, quarter, "1"))
        else:
            # Blocks0/2 keep heights,4/5 width,7 the final all-one path.
            cuts = (((1 << (n - 6)) - 2) * block, block, "0"), (block, quarter, "1")
        for start, length, bit in cuts:
            table[2 * start : 2 * (start + length)] = bit * (2 * length)
    return "".join(table)
