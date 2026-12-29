"""The simplest Flipscript generator: a full tree of reads and jumps."""


def plain(table: str) -> str:
    """Lay a level after a level, then a line printing each answer there is."""
    n = len(table).bit_length() - 1
    zero = 2 * len(table) - 1
    answers = sorted(set(table))
    lines = ["start(0)"]
    for level in range(n):
        below = (4 << level) - 1
        for row in range(1 << level):
            at = len(lines) + 1
            to = [below + 2 * (2 * row + bit) for bit in range(2)]
            if level == n - 1:
                to = [zero + 2 * answers.index(b) for b in table[2 * row : 2 * row + 2]]
            by, more = to[0] - at, to[1] - to[0]
            jump = f"X*{more}+{by}" if more > 0 else f"0-{-more}*X+{by}"
            lines += ["num X=input", f"jump {jump}"]
    ends = "\nstop\n".join(f'output("{answer}")' for answer in answers)
    return "\n".join([*lines, ends])


def _unshared(table: str) -> list[list[int]]:
    """Name each subtable apart, and each row by its answer."""
    n = len(table).bit_length() - 1
    levels = [[(1 << level) + at + 1 for at in range(1 << level)] for level in range(n)]
    return [*levels, [int(bit) for bit in table]]


ROUTES = {
    "shared subtrees": ("subtree_ids", _unshared),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "packed lookup": ("_packed", ...),
    "word array": ("_arrayed", None),
    "counted sums": ("_counted", None),
    "state walk": ("machine", None),
    "loops": ("_rolled", list),
    "one loop reads every input": ("_ONE_LOOP", False),
    "long division": ("_DIVIDED", False),
    "power-of-two clock": ("_CLOCKED", False),
}
