"""The shift-register cost at the bounding block width."""

from bisect import bisect_left


def _tree_ceiling(n: int, depth: int, width: int, shared_names: int) -> int:
    """Bound the tree at each cut for this maximum identifier width."""
    call = width + 11
    wrapper = width + 4
    guard = 14 + (n >= 52)
    branch = max(guard, wrapper)
    bodies = distinct = 0
    ceilings = []
    for height in range(depth, max(depth, min(n, 7)) + 1):
        positions = 1 << max(0, n - height)
        patterns = min(positions, (1 << (1 << height)) - 2)
        distinct += patterns
        body = 2 * (1 << depth) + 11 if height == depth else guard + 2 * call
        bodies += patterns * (body + wrapper)
        if height > depth:
            children = 1 << (1 << (height - 1))
            missing = children**2 - 2 - patterns
            printer_calls = max(0, 4 * children - 4 - 2 * missing)
            printer_width = 1 if n + (1 << depth) + 4 <= 52 else 2
            bodies -= printer_calls * max(0, width - printer_width)
        # A repeated node above the cut leaves at least this much of its
        # second expansion budget after paying for both calls and its wrapper.
        repeats = max(0, shared_names - distinct)
        ceilings.append(
            bodies
            + positions * call
            + (positions - 1) * branch
            - repeats * (branch - wrapper)
        )
    return min(ceilings)


def _shared_ceiling(n: int, depth: int) -> int:
    """Maximize over the feasible identifier widths for this build."""
    block = 1 << depth
    leaves = 1 << max(0, n - depth)
    fixed_names = n + block + 9  # fixed identifiers and reserved keywords
    shorter = 0
    width = 1
    ceilings = []
    spelling_savings = 0
    while shorter < 2 * leaves + fixed_names:
        shared_names = max(0, shorter - fixed_names)
        # Each exhausted width band saves a character in the definition
        # and at least two calls for every shorter shared identifier.
        spelling_savings += 3 * shared_names
        ceilings.append(_tree_ceiling(n, depth, width, shared_names) - spelling_savings)
        shorter += 52**width
        width += 1
    return 17 * n + 12 * block + 50 * depth + 200 + max(ceilings)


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
        "H": min(_shared_ceiling(n, d) for d in range(3, 8)),
    }
