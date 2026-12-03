"""The shift-register cost at the bounding block width."""

from bisect import bisect_left


def _shared_ceiling(n: int, depth: int) -> int:
    """Charge a block body once and budget each incoming tree edge."""
    block = 1 << depth
    leaves = 1 << max(0, n - depth)
    # Two nodes per leaf suffice for the tree. Reserve the fixed names
    # and the five keywords before bounding a shared name's length.
    width = 1
    while 52**width < 2 * leaves + n + block + 9:
        width += 1
    call = width + 11
    wrapper = width + 4
    branch = max(15, wrapper)
    distinct = min(leaves, (1 << block) - 2)
    setup = 17 * n + 12 * block + 50 * depth + 200
    return (
        setup
        + leaves * call
        + (leaves - 1) * branch
        + distinct * (2 * block + 11 + wrapper)
    )


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price a register whose live prefix halves at each shift."""
    depth = min(n, 3 + bisect_left((4, 7, 9, 11), n))
    block = 1 << depth
    high = n - depth
    # Cell names start at index n+2. Each live prefix pays one extra
    # letter for each cell beyond the one-letter alphabet.
    short = max(0, 50 - n)
    first = min(depth + 1, max(1, short.bit_length()))
    shift_extras = 2 * block - (1 << first) - (depth - first + 1) * short
    register = (
        19
        + (n >= 51)
        + (n >= 50)
        + 6 * block
        + max(0, block - short)
        + 11 * depth
        + max(0, n - max(high, 51))
        + shift_extras
    )
    return {
        "D": depth,
        "G": register,
        "H": min(_shared_ceiling(n, d) for d in (4, 5, 6)),
    }
