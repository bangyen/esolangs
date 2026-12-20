"""Default tree/lookup race maxima. See docs/proofs/laserfuck-race.md.

A shared program (:mod:`.shared`) gets its own exact worst steps and bits.
"""

from esolangs.generation.grid import grid_area
from esolangs.generation.lookup import constant_output
from esolangs.languages.laserfuck._chunks import chunk_splits
from esolangs.languages.laserfuck.generator import _laserfuck_weighted, laserfuck
from esolangs.languages.laserfuck.shared import shared_bounds

#: Only the shared route moves to its first hot cell and sets it first.
_SHARED = " }}}>>>+"
#: Only the chunked lookup reads at once, on cell 0.
_CHUNKED = " }}},"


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
    if program.startswith(_SHARED):
        return shared_bounds(program, n)[0]
    if program.startswith(" }}" + "," * n + "}-#/)"):
        return n + 488 + program.partition("\n")[0].endswith("+x")
    rows = program.split("\n")
    if rows[0].startswith(_CHUNKED):
        return _chunk_steps(n, rows)
    if rows[0].startswith(" }}}v"):
        # The snaked lookup has no ring: no run meets a cell twice.
        return len(rows) * max(map(len, rows))
    # A lookup's width plus four steering steps per taken arm, where
    # projection only shrinks T and removes arms.
    return max(_tree_steps(n, rows), 4 * (1 << n) + 57 * n + 8)


def _chunk_steps(n: int, rows: list[str]) -> int:
    """The beam crosses a row once, but for the ring, and its turns."""
    laps = max(
        ((1 << (split - 1)) - 1) * (2 * (1 << (n - 1 - split)) + 18)
        for split in chunk_splits(n)
    )
    return len(rows) * (max(map(len, rows)) + 4) + laps


def _chunk_bits(n: int, rows: list[str]) -> int:
    """A cell's depth takes three bits, its sign and touched flag two.

    Past the cells lie the sum, two counters, the cell read into and the one
    before it; pointer, cursors, beam, jump and dump latch come last.
    """
    cells, split = 1 << (n - 1 - (n - 1) // 2), n // 2
    beam = (len(rows) - 1).bit_length() + (max(map(len, rows)) - 1).bit_length()
    tape = 5 * cells + 3 * (split + 2) + 16
    return tape + (cells + 4).bit_length() + 2 * n.bit_length() + 5 + beam


def _tree_steps(n: int, rows: list[str]) -> int:
    r"""The dearest leaf, 294n+682-2h+2q+r+b (docs/proofs/laserfuck-race.md).

    Each ``#v`` tests a bit and drops its ones to the row whose ``\\`` sits
    under it: row r is q drops deep, skips h bits and ends on answer b.  A
    tree placed any other way gets its height for r, every bit tested.
    """
    tall = 296 * n + 682 + len(rows)
    # By column: the drops and tests before an open ``v``.
    open_: dict[int, tuple[int, int]] = {}
    worst = 0
    for r, row in enumerate(rows):
        drops = tests = 0
        start = row.find("\\") if r else 0
        if r and (start < 0 or start not in open_):
            if "#v" in row or row.endswith("x"):
                return tall
            continue
        if r:
            drops, tests = open_.pop(start)
        at = row.find("#v", start)
        while at >= 0:
            tests += 1
            open_[at + 1] = drops + 1, tests
            at = row.find("#v", at + 2)
        one = row.endswith("+x")
        worst = max(worst, 294 * n + 682 - 2 * (n - tests) + 2 * drops + r + one)
    return worst if not open_ else tall


def _presets(rows: list[str]) -> list[int]:
    """Return the depths a snaked lookup writes before its first read."""
    beam = ""
    for row in rows[3:]:
        # Rows alternate direction; one run left opens with ``v``.
        beam += row[::-1] if row.startswith("v") else row
        if "," in row:
            break
    steps = beam.partition(",")[0]
    return [run.count("-") for run in steps.split("<") if "-" in run]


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
    if lines[0].startswith(_CHUNKED):
        return _chunk_bits(n, lines)
    if lines[0].startswith(" }}}v"):
        # Snaked: the beam spans the grid's rows and columns, the pointer
        # the presets, each of which keeps its depth, sign and touched bit.
        beam = (len(lines) - 1).bit_length() + (max(map(len, lines)) - 1).bit_length()
        presets = _presets(lines)
        tape = sum(depth.bit_length() + 2 for depth in presets)
        return tape + len(presets).bit_length() + 2 * n.bit_length() + 11 + beam
    if len(lines[0]) <= 12 * n + 32:
        # The tree's widest row; a plain lookup reads 53 columns an input.
        return tree
    return max(tree, lookup)


def route_sizes(table: str) -> dict[str, int]:
    """The plain lookup's area; a constant table ships its fixed program."""
    if constant_output(table) is not None:
        return {"lookup": grid_area(laserfuck(table))}
    return {"lookup": grid_area(_laserfuck_weighted(table))}
