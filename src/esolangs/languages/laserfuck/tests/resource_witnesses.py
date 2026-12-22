"""Named witnesses for the generated resource bounds."""


def _spread_prefix(index: int, depth: int) -> int:
    reversed_bits = int(f"{index:0{depth}b}"[::-1], 2)
    return ((1 << depth) - 1) ^ reversed_bits


def spread_table(
    n: int, ones: int, *, merge_pair: bool = False, gray_suffix: bool = False
) -> str:
    """Spread positives over every available prefix and include the last row."""
    depth = (ones - 1).bit_length()
    tail = n - depth
    rows = ["0"] * (1 << n)
    for index in range(ones):
        prefix = _spread_prefix(index, depth)
        suffix = ((1 << tail) - 1) ^ ((prefix.bit_count() ^ depth) & 1)
        if gray_suffix and index:
            suffix = (prefix ^ (prefix >> 1)) & ((1 << tail) - 1)
        row = (prefix << tail) | suffix
        if merge_pair and index == ones - 1:
            # Put the last two sibling prefixes under one parent one level deeper.
            row ^= (1 << tail) | (1 << (tail - 1))
        rows[row] = "1"
    return "".join(rows)
