"""Default tree/lookup race maxima. See docs/proofs/laserfuck-race.md.

A shared program (:mod:`.shared`) gets its own exact worst steps and bits.
"""

from esolangs.generation.grid import grid_area
from esolangs.generation.lookup import constant_output
from esolangs.languages.laserfuck.generator import _laserfuck_weighted, laserfuck
from esolangs.languages.laserfuck.shared import shared_bounds

#: Only the shared route moves to its first hot cell and sets it first.
_SHARED = " }}}>>>+"


def race_areas(n: int, ones: int) -> tuple[int, int]:
    """Largest tree and full lookup areas for 1 ≤ ones ≤ half the rows."""
    depth = (ones - 1).bit_length()
    height = (1 << depth) + (n - depth) * ones
    return (12 * n + 32) * height, 3 * (4 * (1 << n) + 53 * n + 8 - ones)


def crossing(n: int) -> int:
    """First positive-row count at which the full lookup can win, n ≥ 7."""
    width = 12 * n + 32
    intercept = 3 * (4 * (1 << n) + 53 * n + 8)
    for depth in range(n):
        endpoint = 1 << depth
        slope = width * (n - depth) + 3
        gap = intercept - width * endpoint
        if slope * endpoint >= gap:
            return (gap + slope - 1) // slope
    raise AssertionError("the full parity tree exceeds the half-full lookup")


def area(n: int, _: str) -> int:
    """Bound the emitted grid area over all truth tables."""
    # n = 4..6: the plain lookup's maximum, reached by the last-row one-hot
    # table (race_areas at one positive row; exhaustive at n = 4).  Every
    # table races that lookup, so the shipped area is never larger.
    if 4 <= n <= 6:
        return 3 * (4 * (1 << n) + 53 * n + 7)
    if n == 3:
        # Exhaustive: the narrow snake undercuts every tree of 7 or 8 rows,
        # so 106 of the 256 tables reach six rows.
        return 6 * (12 * n + 32)
    if n <= 2:
        return max(1 << n, 3) * (12 * n + 32)
    first = crossing(n)
    return max(min(race_areas(n, ones)) for ones in (first - 1, first))


def execution(n: int, program: str) -> int:
    """Worst seed-2 steps, retaining the tighter bound for constant readers."""
    if n == 3:  # every table run
        return 1575
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[0]
    if program.startswith(" }}" + "," * n + "}-#/)"):
        return n + 488 + program.partition("\n")[0].endswith("+x")
    tree = (1 << n) + 296 * n + 682
    # Width plus four steering steps per taken arm; projection can only
    # shrink the value of T and removes arms.
    return max(tree, 4 * (1 << n) + 57 * n + 8)


def workspace(n: int, program: str) -> int:
    """Worst written bits, including the post-halt output latch."""
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[1]
    tree = 7 * (n + 1) + 3 * n.bit_length() + n + (12 * n + 31).bit_length() + 4
    # The lookup tape holds S answer cells, written leftward, and one cell
    # past them where the first input is read. Each preset answer costs 3
    # bits for a one (-1, touched) and 4 for a zero (-2, touched): 4S -
    # ones. Later reads land on presets: a finished read holds -1 (3 bits),
    # never more than the preset it replaced, and at the peak, while the
    # last input is read, one cell holds the raw ASCII value (7 bits, at
    # most 4 over its preset); the extra cell adds 3. The pointer spans
    # S + 1 cells (n + 1 bits); the single beam sits on row 0 or 1 (1
    # bit) below column 8S (n + 3 bits) with heading at most 3 (2 bits);
    # the `#` skip leaves jumps at most {0} (1 bit); input cursor and
    # reads each count to n (bl(n) bits); the dump latch adds 1. No `*`
    # occurs, so there are no splits, draws, or second starts. The
    # lookup is taken only at ones >= crossing(n) (the spread table
    # attains the tree-area ceiling A(s), which stays below the lookup
    # area for fewer ones), and its tape falls with ones, so the maximum
    # is at ones = crossing(n).  Below n = 7 the lookup races unguarded, so
    # only ones >= 1 holds.
    first = crossing(n) if n >= 7 else 1
    lookup = 4 * (1 << n) - first + 2 * n + 2 * n.bit_length() + 16
    lines = program.split("\n")
    if lines[0].startswith(" }}}v"):
        # Snaked: the same tape, but the beam spans the grid's rows and
        # columns, and the lookup can beat the tree below crossing(n), so
        # only s >= 1 holds; through n=7 every one-hot table ships the tree
        # (all 8, 16, 32, 64, 128 at n=3..7), so s >= 2.  The narrow snake
        # wins two-one tables (2,248 of 3,000 sampled), so the former s >= 4
        # no longer holds.
        beam = (len(lines) - 1).bit_length() + (max(map(len, lines)) - 1).bit_length()
        ones = 2 if n <= 7 else 1
        lookup = 4 * (1 << n) - ones + n + 2 * n.bit_length() + 12 + beam
    return max(tree, lookup)


def route_sizes(table: str) -> dict[str, int]:
    """The plain lookup's area; a constant table ships its fixed program."""
    if constant_output(table) is not None:
        return {"lookup": grid_area(laserfuck(table))}
    return {"lookup": grid_area(_laserfuck_weighted(table))}
