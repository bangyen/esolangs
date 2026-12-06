"""Default tree/lookup race maxima. See docs/proofs/laserfuck-race.md.

A shared program (:mod:`.shared`) gets its own exact worst steps and bits.
"""

from esolangs.languages.laserfuck.shared import shared_bounds

#: Only the shared route moves to its first hot cell and sets it first.
_SHARED = " }}}>>>+"


def race_areas(n: int, ones: int) -> tuple[int, int]:
    """Largest tree and full lookup areas for 1 ≤ ones ≤ half the rows."""
    depth = (ones - 1).bit_length()
    height = (1 << depth) + (n - depth) * ones
    return (12 * n + 32) * height, 3 * (5 * (1 << n) + 53 * n + 7 - ones)


def crossing(n: int) -> int:
    """First positive-row count at which the full lookup can win, n ≥ 7."""
    width = 12 * n + 32
    intercept = 3 * (5 * (1 << n) + 53 * n + 7)
    for depth in range(n):
        endpoint = 1 << depth
        slope = width * (n - depth) + 3
        gap = intercept - width * endpoint
        if slope * endpoint >= gap:
            return (gap + slope - 1) // slope
    raise AssertionError("the full parity tree exceeds the half-full lookup")


def area(n: int, _: str) -> int:
    """Bound the emitted grid area over all truth tables."""
    if n in (5, 6):
        lost = 2 * (n - 4)  # See docs/proofs/laserfuck-race.md.
        return ((1 << n) - lost) * (12 * n + 32)
    if n <= 4:
        return max(1 << n, 3) * (12 * n + 32)
    first = crossing(n)
    return max(min(race_areas(n, ones)) for ones in (first - 1, first))


def execution(n: int, program: str) -> int:
    """Worst seed-2 steps, retaining the tighter bound for constant readers."""
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[0]
    if program.startswith(" }}" + "," * n + "}-#/)"):
        return n + 488 + program.partition("\n")[0].endswith("+x")
    tree = (1 << n) + 296 * n + 682
    if n <= 6:
        return tree
    # Width plus four steering steps per taken arm; projection can only
    # shrink the value of T and removes arms.
    return max(tree, 5 * (1 << n) + 57 * n + 7)


def workspace(n: int, program: str) -> int:
    """Worst written bits, including the post-halt output latch."""
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[1]
    tree = 7 * (n + 1) + 3 * n.bit_length() + n + (12 * n + 31).bit_length() + 4
    if n <= 6:
        return tree
    # Four bits per answer and at most three per input cell, plus one
    # transient ASCII value. The return changes only the selected cell.
    lookup = 7 * (1 << n) + 2 * n + 24 + 2 * n.bit_length()
    return max(tree, lookup)
