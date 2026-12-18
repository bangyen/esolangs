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
    # Below n = 7 these are the tree's maxima; the lookup now races there
    # too and can only lower them.
    if n in (5, 6):
        lost = 2 * (n - 4)  # See docs/proofs/laserfuck-race.md.
        return ((1 << n) - lost) * (12 * n + 32)
    if n == 3:
        # Exhaustive: the narrow snake undercuts every tree of 7 or 8 rows,
        # so 106 of the 256 tables reach six rows.
        return 6 * (12 * n + 32)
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
    # Width plus four steering steps per taken arm; projection can only
    # shrink the value of T and removes arms.
    return max(tree, 4 * (1 << n) + 57 * n + 8)


#: Every table measured (notes/easy-exact/lf_ws.py): 00000110 reaches 48
#: bits at n=3 and 0000000101100100 92 at n=4, the lookup with four ones.
_EXHAUSTIVE_WORKSPACE = {3: 48, 4: 92}


def workspace(n: int, program: str) -> int:
    """Worst written bits, including the post-halt output latch."""
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[1]
    if n in _EXHAUSTIVE_WORKSPACE:
        return _EXHAUSTIVE_WORKSPACE[n]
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
    if n in (5, 6):
        # Below seven inputs each input's ~50-column normalizing arm makes
        # the row wider than 8S, so the column costs bl(width - 1) bits,
        # not n + 3 (9 and 10 here).  No table with fewer than crossing(n)
        # ones ships a lookup (all 529 and 43,745).  Both lookups' geometry
        # depends only on op lengths, 3T - ones with every input essential,
        # and the snaked one is larger at every ones count (notes/easy-exact).
        column = (max(map(len, lines)) - 1).bit_length()
        lookup = 4 * (1 << n) - crossing(n) + n + 13 + column + 2 * n.bit_length()
    if lines[0].startswith(" }}}v"):
        # Snaked: the same tape, but the beam spans the grid's rows and
        # columns, and the lookup can beat the tree below crossing(n), so
        # only s >= 1 holds; at n=7 every one-hot table ships the tree (all
        # 128), so s >= 2.  The narrow snake wins two-one tables (2,248 of
        # 3,000 sampled), so the former s >= 4 no longer holds.
        beam = (len(lines) - 1).bit_length() + (max(map(len, lines)) - 1).bit_length()
        ones = 2 if n == 7 else 1
        lookup = 4 * (1 << n) - ones + n + 2 * n.bit_length() + 12 + beam
    return max(tree, lookup)
