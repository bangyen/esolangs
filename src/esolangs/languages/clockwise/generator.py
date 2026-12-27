"""Clockwise Boolean program generator: a flat indexed lookup on a ring.

One ``!`` per entry in a row of ``!``/``-`` pairs, a Horner-rule index (MSB
first) in the accumulator, and one doubling gadget per input (widths double
eastward).  An ignored input's seven reads run just before the next indexed
input's, which overwrite the bit they leave; inputs past the last essential
one are read on the return rail after printing.

:func:`_clockwise_flat` lays the gadgets in one band, five rows of
``5T + 8n + 4`` when every input is essential.  :func:`_there_and_back` counts
every round of one ring and the table down on one row, west and then east, over a
lane for each kind of pair the last input picks from, both constants sharing one: 5
rows, ``7.5T + 165`` cells, and wins from three essential inputs.
:func:`_shared_lanes`, two such rings, lays half a table each side of three lane
rows, the first input picking one: 8 rows, about ``6.2T`` cells, and wins at n=8
on some random tables and from n=9 on all.  :func:`_four_quarters` stacks two
rings each side of four lane rows, the first two inputs picking a quarter: 13
rows of about ``0.42T`` columns, and wins from n=11.  :func:`quads` indexes all but
the last two inputs, which a one-row router a lane reads: 19 rows of about
``0.23T`` columns, and wins from n=12.  Where ignored ones scatter
:func:`_nested` may win: a last gadget under the table's countdown and the ring
below (:func:`_doubling_ring`), 8 rows, ``8.6T + 200`` cells.
Equal subtables may merge in twos on the way to a shorter lookup
(:func:`_merged_rails`): ``a < b`` on six bits each takes 18,220 cells, a random
table 23,142 (2026-12-27).

Constants read a full input rotation, clear the accumulator and emit the seven
answer bits on a closed two-column ring.  A ``width`` exceeded rotates a stack
of the gadgets counterclockwise (two columns for n <= 2; otherwise the rail
width includes trailing ignored inputs).  ``balance`` may instead split the
table into strips the first inputs select (:func:`_clockwise_banded`): n=8
random 272 -> 174 on a side, n=9 528 -> 270.
Size:
    O(T) cells, T=2**n over all inputs; n=8 random 1847: 2,004 chars,
    n=10 random 1847: 6,716 chars, n=12 random 1847: 22,069 chars;
    n=8 parity: 757 chars, n=8 and: 1,125 chars.
"""

from bisect import bisect_right
from collections.abc import Iterator, Sequence
from functools import cached_property
from itertools import groupby, pairwise
from math import ceil
from typing import NamedTuple

from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
from esolangs.languages.clockwise.quads import quads
from esolangs.languages.clockwise.quarters import four_quarters
from esolangs.runtime._program import Program

# The ring's own columns: 3 descends at the start, 2 climbs into the first
# gadget, 0 climbs home.  Column 1 is the gap that keeps the three apart.
_DESCENT = 3
_CLIMB = 2

# A head is a corner, a gap the descent crosses, seven ``.`` for one input's
# value bit (more where ignored inputs precede it), and the gap the return
# leg climbs -- the next gadget's corner, so the head width is the pitch too.
_READS = 7

# The stacked lookup table occupies rows 1 to 5; row 0 is the entry descent.
_TABLE_ROWS = 5

# The six digit bits both answers share: 0110000 and 0110001 differ in the
# last only.  ``S`` opens the run because the descent crosses a read.
_DIGIT = "S;+;;+;;;S"


def clockwise(truth_table: str, width: int | None = None) -> str:
    """Build a Clockwise program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n``, MSB first; the
    program prints ``'0'`` or ``'1'``.
    """
    total = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant_ring(total, bit)
    used = essential_inputs(truth_table, total)
    return _Lookup(truth_table, total, used).render(width)


def _constant_ring(inputs: int, bit: str, width: int = 2) -> str:
    """Place constant reads/output on a rectangular ring with three turns."""
    commands = "." * (_READS * inputs) + _DIGIT[:-1] + "+" * int(bit) + ";"
    return _command_ring(commands, width)


def _command_ring(commands: str, width: int) -> str:
    """Place a straight command sequence on a closed clockwise perimeter."""
    height = max(2, ceil((len(commands) + 7 - 2 * width) / 2))
    grid = [[" "] * width for _ in range(height)]
    for x, y in ((width - 1, 0), (width - 1, height - 1), (0, height - 1)):
        grid[y][x] = "R"
    positions = (
        [(x, 0) for x in range(width - 1)]
        + [(width - 1, y) for y in range(1, height - 1)]
        + [(x, height - 1) for x in range(width - 2, 0, -1)]
        + [(0, y) for y in range(height - 2, 0, -1)]
    )
    if len(positions) < len(commands):
        raise AssertionError("constant ring has too few command cells")
    for (x, y), command in zip(positions, commands, strict=False):
        grid[y][x] = command
    return "\n".join("".join(row).rstrip() for row in grid)


class _Grid:
    """Sparse character grid with collision-checked placement."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def place(self, x: int, y: int, char: str) -> None:
        """Write ``char`` at ``(x, y)``, refusing an occupied cell."""
        if (x, y) in self.cells:
            raise AssertionError(
                f"two cells at {(x, y)}: {self.cells[(x, y)]!r}, {char!r}"
            )
        self.cells[(x, y)] = char

    def lay(self, x: int, y: int, line: str) -> None:
        """Write ``line`` east from ``(x, y)``, all but its blanks."""
        for at, char in enumerate(line, x):
            if char != " ":
                self.place(at, y, char)

    def lay_head(self, corner_x: int, y: int, head_reads: int) -> None:
        """Lay a gadget's corner and the reads that follow it."""
        self.place(corner_x, y, "R")
        for i in range(head_reads):
            self.place(corner_x + 2 + i, y, ".")

    def height(self) -> int:
        """Return the number of rows the placed cells occupy."""
        return max(y for _, y in self.cells) + 1

    def span(self) -> int:
        """Return the number of columns the placed cells occupy."""
        return max(x for x, _ in self.cells) + 1

    def render(self) -> str:
        """Join rows into text, stripping trailing filler.

        The interpreter pads short rows, so trailing filler is never reached.
        """
        span = self.span()
        grid = [[" "] * span for _ in range(self.height())]
        for (x, y), char in self.cells.items():
            grid[y][x] = char
        return "\n".join("".join(row).rstrip() for row in grid)


class _Layout(NamedTuple):
    """A laid-out lookup: its cells, input counts, digit-tail row and shift."""

    grid: _Grid
    inputs: int
    n: int
    digit: int
    return_gap: int


class _Lookup:
    """Share the projected table and width-independent drawings."""

    def __init__(self, table: str, total: int, used: list[int]) -> None:
        self.table, self.total, self.used = table, total, used
        self.indexed = read_at(table, used, total)
        self.trailing = total - used[-1] - 1
        self.reads = _head_widths(total, used)

    @cached_property
    def flat(self) -> str:
        return _clockwise_flat(self.indexed, self.reads, self.trailing)

    @cached_property
    def stacked(self) -> tuple[_Layout, str]:
        grid = _Grid()
        digit = _layout_lookup(grid, self.reads, self.indexed)
        return_gap = _shift_return_rail(grid, self.trailing)
        layout = _Layout(
            grid, self.total, len(self.reads), digit + return_gap, return_gap
        )
        return layout, grid.render()

    @cached_property
    def level(self) -> list[str]:
        """The lookups that run east: flat, nested, there and back, and merged."""
        found: list[str | None] = [self.flat]
        if len(self.used) < self.total and len(self.used) >= 4:
            found.append(_nested(self.indexed, self.reads, self.trailing))
        found.append(_there_and_back(self.table, self.total, self.used))
        found.append(
            _merged(self.indexed, self.reads, self.trailing, grid_area(self.flat))
        )
        return list(filter(None, found))

    def render(self, width: int | None) -> str:
        """Choose the smallest lookup, or stand the stacked one on its side."""
        candidates = self.level
        if width is not None:
            layout, program = self.stacked
            candidates = [p for p in candidates if grid_width(p) <= width]
            candidates.append(_fit_width(self.table, layout, program, width))
        return min(candidates, key=lambda p: (grid_area(p), len(p)))


def _merged_rails(table: str) -> tuple[str, list[list[int]]]:
    """Return the entries of the distinct subtables and the rails that lead there.

    Two equal subtables land on one pair of entries, whose low bit the next
    read overwrites; a third gets a pair of its own.  A pair lies at the mean
    place of its arrivals, a place doubling modulo 1 a level once pairs merge, as
    an index does: that keeps the steps between neighbours on a rail short.
    """
    states = [table]
    places = [0.0]
    rails = []
    for _ in range(len(table).bit_length() - 2):
        half = len(states[0]) // 2
        entries = [part for s in states for part in (s[:half], s[half:])]
        groups: list[list[int]] = []
        waiting: dict[str, list[int]] = {}
        for i, entry in enumerate(entries):
            if (group := waiting.pop(entry, None)) is not None:
                group.append(i)
            else:
                groups.append([i])
                waiting[entry] = groups[-1]
        count = len(entries)
        spread = [(i + 0.5) / count for i in range(count)]
        if len(groups) < count:
            spread = [2 * places[i // 2] % 1 for i in range(count)]
        placed = sorted(
            (sum(spread[i] for i in group) / len(group), group) for group in groups
        )
        rail = [0] * count
        for state, (_, group) in enumerate(placed):
            for low, i in enumerate(group):
                rail[i] = 2 * state + low
        rails.append(rail)
        states = [entries[group[0]] for _, group in placed]
        places = [place for place, _ in placed]
    return "".join(states), rails


def _merged(table: str, reads: list[int], trailing: int, area: int) -> str | None:
    """Return the lookup of :func:`_merged_rails`, or None if past ``area``.

    A random table's rails step past ``T**2``, so a loser must not be drawn.
    """
    indexed, rails = _merged_rails(table)
    # Five rows of a rail's steps and two columns an entry.
    if 5 * (sum(map(_rail_span, rails)) + 2 * len(indexed)) >= area:
        return None
    return _clockwise_flat(indexed, reads, trailing, rails)


def _rail_span(values: Sequence[int]) -> int:
    """Columns of a gadget's entries and the steps between their rail values."""
    steps = sum(max(1, abs(b - a)) for a, b in pairwise(values))
    return len(values) + steps + max(0, values[0] - 1)


def _place_gadget(
    grid: _Grid,
    corner: int,
    top: int,
    count: int,
    values: Sequence[int],
    *,
    compact: bool = False,
) -> int:
    """Lay one head and its counting gadget; return the next corner.

    Entry ``i``, where the accumulator runs out, leaves ``values[i]``: the
    rail under the entries runs west over the steps between them, nonzero at
    every entry it passes because no two values agree.

    ``compact`` turns the climb into the next head on the return row, east of
    the last group, instead of on a row of its own below the gadget.
    """
    grid.lay_head(corner, top, count)
    base = corner + count + 3
    # The first value past 1 is added under the entry's approach.
    for x in range(1, values[0]):
        grid.place(base + x - 1, top + 1, "+")
    east = base + max(0, values[0] - 1)
    grid.place(base - 1, top + 1, "R")
    for at, value in enumerate(values):
        if at:
            step = value - values[at - 1]
            grid.place(east + 1, top, "-")
            for x in range(abs(step)):
                grid.place(east + 1 + x, top + 1, "+" if step > 0 else "-")
            east += 1 + max(1, abs(step))
        grid.place(east, top, "!")
        grid.place(east, top + 1, "!")
    if values[0]:
        grid.place(base, top - 1, "+")
    for x, y in ((base - 1, top - 1), (east + 2, top - 1)):
        grid.place(x, y, "R")
    u_row = top + 1 if compact else top + 2
    grid.place(east + 2, u_row, "R")
    grid.place(east + 1, u_row, "R")
    return east + 1


def _doubling(inputs: int) -> list[list[int]]:
    """The rails that double each gadget's index."""
    return [[*range(0, 4 << level, 2)] for level in range(inputs - 1)]


def _clockwise_flat(
    indexed: str,
    reads: list[int],
    trailing: int,
    rails: Sequence[Sequence[int]] | None = None,
) -> str:
    """Lay the gadgets in one two-row band, each east of the last: O(T) area.

    Gadget ``l`` returns west and climbs.  Instead of the next head above it,
    the pointer climbs one row more, runs east over the gadget's top, drops
    past its east end, turns back under it and climbs into the next head on
    the same two rows, so the stack of ``n`` gadget rows becomes one band.
    The digit run opens row 0.  Rows: 0 start and wire, 1-2 gadgets, 3 wire
    dip, 1-4 table.  Trailing inputs are read on the return row west of the
    table, or down a left rail when that stretch is too short.
    """
    # A gadget doubles its entry's index by default.
    rails = rails or _doubling(len(reads))
    # The table starts east of the digit run, every head and every gadget.
    corner = len(_DIGIT) - 1
    start = corner + reads[-1] + 3
    for count, values in zip(reads, rails, strict=False):
        start += count + 3 + _rail_span(values)
    on_return = _READS * trailing < start
    top = 1 if on_return or not trailing else _READS * trailing - 1
    grid = _Grid()
    for i, char in enumerate(_DIGIT):
        grid.place(i, 0, char)
    grid.place(corner + 1, 0, "R")
    # The descent is column corner + 1; the U-turn closes under the first head.
    grid.place(corner + 1, top + 2, "R")
    grid.place(corner, top + 2, "R")

    for count, values in zip(reads, rails, strict=False):
        corner = _place_gadget(grid, corner, top, count, values)

    grid.lay_head(corner, top, reads[-1])
    for entry, bit in enumerate(indexed):
        x = start + 2 * entry
        grid.place(x, top, "!")
        if bit == "1":
            grid.place(x, top + 1, "+")
        grid.place(x, top + 2, ";")
        # A one turns on ``?`` (acc 1), a zero on ``!`` (acc 0).
        grid.place(x, top + 3, "?" if bit == "1" else "!")
        if entry + 1 < len(indexed):
            grid.place(x + 1, top, "-")
        if entry:
            # The return row's gap west of the turn: ``S`` lets the previous
            # entry's ``?`` pass, ``+`` keeps its ``!`` passing.
            grid.place(x - 1, top + 3, "S" if indexed[entry - 1] == "1" else "+")
    grid.place(0, top + 3, "R")
    if on_return:
        for x in range(1, _READS * trailing + 1):
            grid.place(x, top + 3, ".")
    else:
        for y in range(1, top + 3):
            grid.place(0, y, "." if y <= _READS * trailing else "+")
    return grid.render()


def _orders(total: int, used: list[int]) -> Iterator[tuple[int, list[int]]]:
    """Yield each step ``s`` and order of ``used`` that a ring can read.

    The bits rotate, so all but the last stand ``s`` inputs apart, round the end.
    """
    for step in range(1, total + 1):
        for first in used:
            ring = [(first + step * at) % total for at in range(len(used) - 1)]
            left = set(used) - set(ring)
            if len(left) == 1 and set(ring) < set(used):
                yield step, [*ring, *left]


def _there_and_back(table: str, total: int, used: list[int]) -> str | None:
    """Return the lookup in five rows, one countdown for the ring and the table.

    None unless :func:`_orders` has an order, since a round of the ring always reads
    as much.  Row 1 has an ``!`` a pair of entries.  A round comes west, turns north
    where its number ``y`` runs out, and leaves ``2y`` on row 0, on to the next read.
    The start counts as 1, so after ``k`` inputs ``y`` is their index and ``2^k``, and
    all but the last pass every pair.  That round turns about and comes back east
    with the index alone, turns south where it runs out and west into the lane of
    its pair: both constants, ``01`` and ``10``, rows 2 to 4.  A constant is the
    parity of the ``+`` it passes, at least one before each turn.

    The start goes east along row 1 first, below 0, so that no ``!`` turns it.
    Only 0 turns on an ``!`` and all but 0 on a ``?``, so where two ways meet one
    has 0 and the other has not.  :func:`_shared_lanes` is returned where smaller.
    """
    if len(used) == 1:
        return None

    def reads(plan: tuple[int, list[int]]) -> tuple[int, int, int, int]:
        """The inputs the start skips, a round and the last read take, and the rest."""
        step, order = plan
        last = (order[-1] - order[-2]) % total
        return (order[0] + 1 - step) % total, step, last, total - order[-1] - 1

    plan = min(_orders(total, used), key=lambda plan: sum(reads(plan)), default=None)
    if plan is None:
        return None
    skipped, step, final, trailing = ("." * (_READS * many) for many in reads(plan))
    # Columns: where the way back starts, where the constants' lane goes down to the
    # next, printed and 0, and the first and the last pair.
    back = max(len(_DIGIT), len(trailing) - 1)
    drop = back + 3
    west = drop + 4 + len(final)
    indexed = read_at(table, plan[1], total)
    pairs = [indexed[at : at + 2] for at in range(0, len(indexed), 2)]
    east = west + 3 * (len(pairs) - 1)
    corner = east + max(4 + len(step), 5 + len(skipped))
    grid = _Grid()
    grid.lay(0, 0, _DIGIT)
    for row, line in enumerate(("?-RRR", "R", "R RR")):
        grid.lay(back, row, line)
    grid.lay(drop + 2, 2, "S;")
    grid.lay(drop + 1, 3, "!+;" + final)
    grid.lay(drop + 2, 4, ";+" + final)
    grid.lay(0, 3, "!S" + trailing)
    grid.lay(0, 4, "R+" + trailing)
    lanes = {"00": 2, "11": 2, "01": 3, "10": 4}
    odd: dict[int, int] = {}
    for x, pair in zip(range(west, east + 1, 3), pairs, strict=True):
        grid.lay(x, 0, "!++" if x < east else "!--!" + step)
        grid.lay(x, 1, "!-" if x < east else "!   ++")
        lane = lanes[pair]
        one = int(pair == "11")
        steps = one if lane == 2 else 0
        if lane in odd:
            steps = 2 - (one != odd[lane])
        odd[lane] = one
        grid.lay(x - steps, lane, "+" * steps + "!")
    grid.lay(east + 3, 2, "RS" + skipped)
    for row in range(3):
        grid.lay(corner, row, "R")
    # Two such rings, a half table each, may share their lanes, or four.
    found = [grid.render(), _shared_lanes(table, total, used)]
    least = min(grid_area(p) for p in found if p)
    found.append(_four_quarters(table, total, used, least))
    found.append(_quads(table, total, used))
    return min(filter(None, found), key=lambda p: (grid_area(p), len(p)))


def _four_quarters(table: str, total: int, used: list[int], area: int) -> str | None:
    """Return :func:`four_quarters` unless it cannot beat ``area``.

    Its 13 rows need 3 columns a pair of a quarter and about 100 for the ends,
    so it is not placed below n=10.  None unless every input is used: a round
    always reads as much.
    """
    if len(used) < total or total < 5 or 13 * (3 * len(table) // 8 + 100) >= area:
        return None
    return four_quarters(table)


def _quads(table: str, total: int, used: list[int]) -> str | None:
    """Return :func:`quads` where it can win.

    19 rows at about 3.6 columns a quad and 270 for the ends: it wins from
    n=12 on random tables (0.973 at n=12, 0.851 at n=14) and never below n=10
    (1.36 to 1.41).  None unless every input is used, as :func:`_four_quarters`.
    """
    if len(used) < total or total < 10:
        return None
    return quads(table)


# Lane rows of the two halves: the upper's as in :func:`_there_and_back`, the
# lower's turned half a turn, so each half's constants have a row to themselves.
_UPPER_LANES = {"00": 2, "11": 2, "01": 3, "10": 4}
_LOWER_LANES = {"00": 4, "11": 4, "01": 3, "10": 2}
# The upper's tails end at column 32, so pairs start at 33.
_SHARED_START = 33


def _shared_lanes(table: str, total: int, used: list[int]) -> str | None:
    """Return the lookup in eight rows, a half table each side of three lane rows.

    The first input picks a half: 1 the upper, rows 0 to 4 laid as in
    :func:`_there_and_back`, 0 the lower, the same turned half a turn on rows 2
    to 6, whose pointers climb into the lanes and run east.  Row 7 brings the
    lower home.  Each half's pairs stand three columns apart and both share
    the lanes, placed west to east: a column takes the next pair of each half
    it can, each half taking turns when only one fits.  A pair can go where
    the upper's lane is above the lower's or the same, a ``+`` parts two
    ``!`` in a row unless the west one is the upper's and the east the
    lower's, and a constant takes the parity of the ``+`` west of it, or of
    the lower's east of it.  Random tables need a blank column one in 35.

    None unless every input is used, since a round always reads as much.
    """
    if len(used) < total or total < 4:
        return None
    half = len(table) // 2
    upper = [table[half + at : half + at + 2] for at in range(0, half, 2)]
    lower = [table[at : at + 2] for at in range(0, half, 2)][::-1]
    grid = _Grid()
    lanes: tuple[int, ...] = (2, 3, 4)
    odd = dict.fromkeys(lanes, 0)
    last: dict[int, str | None] = dict.fromkeys(lanes)
    free: dict[int, list[int]] = {row: [] for row in lanes}
    tops: list[int] = []
    bottoms: list[int] = []
    x = _SHARED_START
    while len(tops) != len(upper) or len(bottoms) != len(lower):
        i, j = len(tops), len(bottoms)
        fits = []
        for top, bottom in ((1, 1), (1, 0), (0, 1), (0, 0)):
            if top and (i == len(upper) or (tops and x < tops[-1] + 3)):
                continue
            if bottom and (j == len(lower) or (bottoms and x < bottoms[-1] + 3)):
                continue
            # The rows each pointer climbs past: above ``a``, below ``b``.
            a = _UPPER_LANES[upper[i]] if top else 0
            b = _LOWER_LANES[lower[j]] if bottom else 9
            if top and bottom and a > b:
                continue
            turns = {a: "U"} if top else {}
            if bottom:
                turns[b] = "S" if b in turns else "L"
            plan = {}
            for row, kind in turns.items():
                before = last[row]
                least = int(before is not None and (before != "U" or kind != "L"))
                want = None
                if row == 2 and kind != "L" and upper[i] in ("00", "11"):
                    want = int(upper[i][0])
                if row == 4 and kind != "U" and lower[j] in ("00", "11"):
                    want = int(lower[j][0])
                room = range(least, len(free[row]) + 1)
                steps = [k for k in room if want in (None, (odd[row] + k) % 2)]
                if not steps:
                    break
                plan[row] = steps[0], kind
            else:
                fits.append((top, bottom, a, b, plan))
        top, bottom, a, b, plan = max(
            fits, key=lambda fit: (fit[0] + fit[1], fit[0] if i <= j else fit[1])
        )
        for row in lanes:
            if row in plan:
                count, kind = plan[row]
                for at in free[row][len(free[row]) - count :]:
                    grid.place(at, row, "+")
                odd[row] = (odd[row] + count) % 2
                free[row], last[row] = [], kind
                grid.place(x, row, "!")
            elif not row < a and not row > b:
                free[row].append(x)
        if top:
            tops.append(x)
        if bottom:
            bottoms.append(x)
        x += 1
    # The lower's tails, turned, end on column ``home``; a constant's ``+`` east of
    # it are all the row's but those west of it, so the row's count must be even.
    home = grid.span() + 24
    if odd[4]:
        grid.place(home - 17, 4, "+")
    _shared_ends(grid, tops, bottoms, home)
    return grid.render()


def _shared_ends(grid: _Grid, tops: list[int], bottoms: list[int], home: int) -> None:
    """Draw both halves' countdowns, the west block, the corners and row 7."""
    reads = "." * _READS
    for x in tops[:-1]:
        grid.lay(x, 0, "!++")
        grid.lay(x, 1, "!-")
    east = tops[-1]
    grid.lay(east, 0, "!--")
    grid.lay(east, 1, "!   ++")
    # The upper's corner stands east of the lower's tails, its start on row 2.
    corner = home + 9
    grid.lay(home + 1, 0, "!" + reads + "R")
    grid.place(corner, 1, "R")
    grid.lay(home + 1, 2, "RS")
    grid.place(corner, 2, "R")
    for y in bottoms[1:]:
        grid.lay(y - 2, 6, "++!")
        grid.lay(y - 1, 5, "-!")
    grid.lay(bottoms[0] - 2, 6, "--!")
    grid.place(bottoms[0], 5, "!")
    # The digit, input 0 and its branch, then the upper's turn about and tails.
    grid.lay(0, 0, _DIGIT + reads + "!-?-RRR")
    grid.place(19, 1, "R")
    grid.lay(19, 2, "R RR S;")
    grid.lay(23, 3, "!+;" + reads)
    grid.lay(24, 4, ";+" + reads)
    # Row 4 climbs on 13 into row 3, past the lower's start dropping down 17.
    grid.lay(13, 1, "RR")
    grid.place(13, 4, "R")
    grid.lay(14, 3, "?S")
    grid.lay(0, 3, "!S")
    # The lower's corner, entered from 17.
    grid.lay(9, 5, "R++")
    grid.lay(9, 6, "R" + reads + "!")
    # The lower's tails and turn about, as in :func:`_there_and_back` turned.
    grid.lay(home - 23, 2, reads + "+;")
    grid.lay(home - 1, 2, "+R")
    grid.lay(home - 23, 3, reads + ";+!")
    grid.lay(home - 1, 3, "S!")
    grid.lay(home - 16, 4, ";S RR R")
    grid.place(home - 10, 5, "R")
    grid.lay(home - 14, 6, "RRR-?")
    grid.lay(home - 2, 7, "+SR")
    grid.place(0, 7, "R")


def _nested(indexed: str, reads: list[int], trailing: int) -> str:
    """Return the lookup in eight rows, its last gadget under the table's countdown.

    The table's countdown is row 0.  The start runs over it, below 0 from the first
    ``-``, so that no ``!`` turns it, and drops to the ring of :func:`_doubling_ring`
    on rows 6 and 7.  That needs one width of reads; else there is a gadget an input,
    and a ninth row.  The last gadget, rows 1 and 2, spaces its entries four columns
    apart: what falls from the table passes a ``-`` over a ``+``, or blanks.

    Each pair of entries goes to one of three lanes, rows 5 to 3: both constants,
    ``01`` and ``10``.  A constant is the parity of the ``+`` it passes on its way
    west, at least one before each turn.  Two alike side by side have one cell
    between them and need two ``+``, so a blank column parts them on every row.
    """
    pairs = [int(indexed[at : at + 2], 2) for at in range(0, len(indexed), 2)]
    tail = "." * (_READS * trailing)
    last = "." * reads[-1]
    # The last gadget's entries start here, clear of the lanes' ends and of the
    # reads on row 2; its input climbs in on column up, and out one east.
    head = reads[-2] + 1
    body = max(len(_DIGIT) + 1 + head, 8 + len(last + tail))
    up = body - head - 2
    lanes = {0: 5, 1: 4, 2: 3, 3: 5}

    pads: list[int] = []
    adds: list[tuple[int, int]] = []
    seen: dict[int, int] = {}
    parity = 0
    for at, pair in enumerate(pairs):
        lane, x = lanes[pair], body + 1 + 2 * at
        steps = int(lane in seen)
        if lane == 5:
            steps = pair & 1 if lane not in seen else 2 - ((pair & 1) != parity)
            parity = pair & 1
            if steps == 2 and seen[lane] == at - 1:
                pads.append(x)
        adds += [(at, lane)] * steps
        seen[lane] = at

    def column(x: int) -> int:
        return x + bisect_right(pads, x)

    grid = _Grid()
    for x, char in enumerate(_DIGIT):
        grid.place(x, 0, char)
    for x in range(body, body + 2 * len(pairs), 4):
        for right, row, char in (
            *((0, 1, "!"), (0, 2, "!"), (1, 1, "-")),
            *((1, 2, "+"), (2, 2, "+")),
        ):
            grid.place(column(x + right), row, char)
    for at, pair in enumerate(pairs):
        x = column(body + 1 + 2 * at)
        grid.place(x, 0, "!")
        if at + 1 < len(pairs):
            grid.place(x + 1, 0, "-")
        grid.place(x, lanes[pair], "!")
    for (at, lane), repeat in groupby(adds):
        for left, _ in enumerate(repeat, 1):
            grid.place(column(body + 1 + 2 * at) - left, lane, "+")
    return _nested_ends(grid, reads, tail, body, up)


def _nested_ends(grid: _Grid, reads: list[int], tail: str, body: int, up: int) -> str:
    """Draw the lanes' ends, the climbs west of the table and the ring below."""
    grid.place(up, 1, "R")
    grid.place(up + 1, 2, "R")
    grid.place(up + 2, 2, "+")
    # Only the start comes with 0.
    grid.place(up + 1, 0, "?")
    grid.place(up + 2, 0, "-")
    for x in range(body - reads[-2], body):
        grid.place(x, 2, ".")
    last = "." * reads[-1]
    for row, end in ((5, ";"), (4, last + ";"), (3, last + "+;")):
        # Westward from the table, past the climb.
        columns = (x for x in range(4, body) if x != up)
        for x, char in zip(columns, reversed(end + tail), strict=False):
            grid.place(x, row, char)
    # The two lower lanes join column 0, and the top one turns round above it.
    for row, line in enumerate(("  RR", "!S R", "+ R", "!S", "R+S"), 1):
        for x, char in enumerate(line):
            if char != " ":
                grid.place(x, row, char)
    below = _Grid()
    if len(set(reads[:-2])) == 1:
        # Every index of the inputs before the last gadget's, but for two.
        _doubling_ring(below, reads[0], (1 << len(reads) - 2) - 2)
    else:
        corner = 0
        for level, held in enumerate(reads[:-3]):
            values = range(0, 4 << level, 2)
            corner = _place_gadget(below, corner, 1, held, values, compact=True)
        below.lay_head(corner, 1, reads[-3])
    east = max(grid.span(), up + below.span())
    grid.place(east, 0, "R")
    grid.place(east, 1, "S")
    for (x, y), char in below.cells.items():
        grid.place(east - x, 8 - y, char)
    grid.place(up, 7, "R")
    return grid.render()


def _doubling_ring(grid: _Grid, held: int, entries: int) -> None:
    """Index several inputs on rows 1 and 2, a round of the ring an input.

    A round reads an input and leaves at the entry the number ``x`` is, which adds
    ``2x + 2``: after ``k`` inputs it is their index and ``2^k - 2``.  The round that
    first passes every entry runs on east with the index alone.  Only the start
    comes to the ring's corner with 0.
    """
    grid.place(0, 2, "?")
    grid.place(0, 1, "R")
    for x in range(1, held + 1):
        grid.place(x, 1, ".")
    for x in (1, 2):
        grid.place(x, 2, "+")
    for entry in range(entries):
        x = held + 1 + 3 * entry
        for right, row, char in ((0, 1, "!"), (1, 1, "-"), (0, 2, "!")):
            grid.place(x + right, row, char)
        if entry:
            for left in (1, 2):
                grid.place(x - left, 2, "+")


def _clockwise_banded(
    truth_table: str, split: int, *, lookup: _Lookup | None = None
) -> str:
    """Select one of ``2**split`` strips by the first inputs, then look up.

    The top is the lookup for the first ``split`` indexed inputs with its
    table cut to the countdown: entry ``h`` drops a column, east of every
    strip, to a ``!`` that turns west into strip ``h`` with the accumulator
    zero, as the digit tail leaves it.  Each strip is the lookup for the
    remaining inputs over its slice of the table, climbed into from below.
    Every strip leaves west along its table's return row onto one rail up
    column 0: an ``S`` lets its ``!`` turn north, and the ``+`` above makes
    the accumulator nonzero, so lower strips' rails pass the ``!`` straight.
    Inputs after the last indexed one are read on the rail above the strips.
    """
    if lookup is None:
        total = _validate_truth_table(truth_table)
        lookup = _Lookup(truth_table, total, essential_inputs(truth_table, total))
    trailing, indexed, reads = lookup.trailing, lookup.indexed, lookup.reads
    strips, width = 1 << split, 1 << (len(reads) - split)

    strip_cells = [
        _banded_lookup(reads[split:], indexed[h * width : (h + 1) * width])
        for h in range(strips)
    ]
    climb = _TABLE_ROWS + 1 + 2 * (len(reads) - split - 1)
    span = _prune_strips(strip_cells, climb)
    top, start = _merge_top(reads, split, strips, span)
    first = _rail_top(top, trailing)

    cells = dict(top)
    for h, strip in enumerate(strip_cells):
        offset = first + h * climb - 1
        for (x, y), char in strip.items():
            cells[x, y + offset] = char
        cells[start + 2 * h, climb + offset] = "!"
    grid = _Grid()
    grid.cells = cells
    return grid.render()


def _banded_lookup(head_reads: list[int], table: str) -> dict[tuple[int, int], str]:
    """Lay one lookup (the top or one strip) on a scratch grid; return its cells."""
    grid = _Grid()
    _layout_lookup(grid, head_reads, table)
    return grid.cells


def _prune_strips(strip_cells: list[dict[tuple[int, int], str]], climb: int) -> int:
    """Strip-pruning phase: cut each strip to its body and give it its lane.

    A strip keeps its heads, gadgets and table; its own entry descent,
    digit tail and exit turn give way to the shared ones.  The lane sits
    on row ``climb``.  Returns the strips' span: two columns clear of
    their eastmost cell, where the top's drop columns must stay east of.
    """
    for cells in strip_cells:
        for x, y in list(cells):
            if y == 0 or y >= climb or (x, y) == (0, _TABLE_ROWS):
                del cells[x, y]
        cells[_CLIMB, climb] = "R"
        # The lane runs west, so the digit is spelt backwards.
        for i, char in enumerate(reversed(_DIGIT)):
            cells[_DESCENT + i, climb] = char
        cells[1, _TABLE_ROWS] = "S"
        cells[0, _TABLE_ROWS] = "!"
        cells[0, _TABLE_ROWS - 1] = "+"
    return max(x for cells in strip_cells for x, _ in cells) + 2


def _merge_top(
    reads: list[int], split: int, strips: int, span: int
) -> tuple[dict[tuple[int, int], str], int]:
    """Top-merge phase: cut the selector lookup down to the countdown row.

    The top keeps its heads and gadgets.  Its table body and digit tail
    go (each strip's lane prints the digit), and so do the four rows the
    body held: nothing else crosses them but the descent and the climb.
    Returns the top's cells and the first drop column: entry ``h`` drops
    at ``start + 2 * h``, east of every strip.
    """
    raw = _banded_lookup(reads[:split], "0" * strips)
    start = min(x for (x, y), char in raw.items() if y == 1 and char == "!")
    digit = _TABLE_ROWS + 1 + 2 * (split - 1)
    top = {
        (x, y if y <= 1 else y - _TABLE_ROWS + 1): char
        for (x, y), char in raw.items()
        if not (1 <= y <= _TABLE_ROWS and x >= start)
        and (x, y) != (0, _TABLE_ROWS)
        and y < digit
    }
    top[_DESCENT, digit - _TABLE_ROWS + 1] = "R"
    top[_CLIMB, digit - _TABLE_ROWS + 1] = "R"
    # The columns drop past the top's own gadgets, which from eight strips
    # reach east of its table.
    start = max(start, span, max(x for x, _ in top) + 2)
    for h in range(strips):
        top[start + 2 * h, 1] = "!"
        if h + 1 < strips:
            top[start + 2 * h + 1, 1] = "-"
    return top, start


def _rail_top(top: dict[tuple[int, int], str], trailing: int) -> int:
    """Rail phase: read the trailing inputs down the top's west edge.

    The rail reads trailing inputs where no strip's ``!`` follows.
    Returns the first row below the top, where the strips stack.
    """
    first = max(max(y for _, y in top) + 1, _READS * trailing + 2)
    for y in range(1, _READS * trailing + 1):
        top[0, y] = "."
    return first


def _head_widths(total: int, used: list[int]) -> list[int]:
    """Read-run width of each head: seven reads per input.

    An ignored input's seven reads run just before the next indexed input's,
    which overwrite the bit they leave; the widths accumulate accordingly.
    """
    widths: list[int] = []
    pending = 0
    for position in range(total):
        pending += _READS
        if position in used:
            widths.append(pending)
            pending = 0
    return widths


def _layout_lookup(grid: _Grid, reads: list[int], indexed: str) -> int:
    """Lay the indexed-lookup grid; return the digit-tail start row.

    Row 0 sends the pointer down; rows 1 to 5 hold the table; below that,
    one gadget per level covers every value its partial index can hold.
    The shared digit bits go on the descent column where nothing else
    crosses it.
    """
    n = len(reads)
    size = len(indexed)
    # A gadget starts a head's width right of the one below.
    corner = [_CLIMB]
    for count in reads[:-1]:
        corner.append(corner[-1] + 2 + count)

    grid.place(_DESCENT, 0, "R")
    start = corner[n - 1] + 2 + reads[n - 1] + 1
    grid.lay_head(corner[n - 1], 1, reads[n - 1])
    for entry in range(size):
        grid.place(start + 2 * entry, 1, "!")
        if entry + 1 < size:
            grid.place(start + 2 * entry + 1, 1, "-")
        if indexed[entry] == "1":
            grid.place(start + 2 * entry, 2, "+")
        grid.place(start + 2 * entry, 3, ";")
        # ``S`` under every entry, so the row's length says nothing.
        grid.place(start + 2 * entry, 4, "S")
        grid.place(start + 2 * entry, _TABLE_ROWS, "!")
        if entry + 1 < size:
            grid.place(start + 2 * entry + 1, _TABLE_ROWS, "+")
    # The corridor turns up the left edge; reaching the origin halts.
    grid.place(0, _TABLE_ROWS, "R")

    for level in range(n - 1):
        # A level's gadget covers every value its partial index can hold.
        row = _TABLE_ROWS + 1 + 2 * (n - 2 - level)
        base = corner[level + 1] + 1
        groups = 1 << (level + 1)
        grid.lay_head(corner[level], row, reads[level])
        grid.place(base - 1, row + 1, "R")
        for group in range(groups):
            grid.place(base + 3 * group, row, "!")
            grid.place(base + 3 * group, row + 1, "!")
            if group + 1 < groups:
                grid.place(base + 3 * group + 1, row, "-")
                grid.place(base + 3 * group + 1, row + 1, "+")
                grid.place(base + 3 * group + 2, row + 1, "+")

    # The shared digit bits go where nothing else crosses the descent.
    digit = _TABLE_ROWS + 1 + 2 * (n - 1)
    for i, char in enumerate(_DIGIT):
        grid.place(_DESCENT, digit + i, char)
    grid.place(_DESCENT, digit + len(_DIGIT), "R")
    grid.place(_CLIMB, digit + len(_DIGIT), "R")
    return digit


def _shift_return_rail(grid: _Grid, trailing: int) -> int:
    """Shift every cell down and rerun the left-rail reads; return the shift.

    Separate the trailing inputs' return reads from the entry descent.  Two
    increments keep the lean rotation's return sentinel nonzero when a read
    clears its bit.  A zero shift leaves the grid untouched.
    """
    if not trailing:
        return 0
    gap = _READS * trailing - 2
    grid.cells = {(x, y + gap): char for (x, y), char in grid.cells.items()}
    del grid.cells[_DESCENT, gap]
    grid.cells[_DESCENT, 0] = "R"
    for y in range(1, gap + _TABLE_ROWS):
        grid.cells[0, y] = "." if y <= _READS * trailing else "+"
    return gap


def _fit_width(
    truth_table: str, layout: _Layout, program: str, width: int | None
) -> str:
    """Return ``program``, or its lean rotation (two columns, n <= 2) past ``width``."""
    if width is None or layout.grid.span() <= width:
        return program
    lean = _lean_rotate(layout)
    # Only n <= 2 has a two-column form (its prefix handles n == 2 alone).
    if layout.inputs <= 2 and grid_width(lean) > width:
        return _clockwise_two_columns(truth_table)
    return lean


def _render(rotated: dict[int, dict[int, str]], nrows: int) -> str:
    """Join sparse ``{row: {col: char}}`` cells into text, ``nrows`` lines."""
    return "\n".join(
        "".join(
            rotated.get(row, {}).get(col, " ")
            for col in range(max(rotated.get(row, {}), default=-1) + 1)
        )
        for row in range(nrows)
    )


def _lean_rotate(layout: _Layout) -> str:
    """Share entry and return rails using zero/nonzero gates around the lookup."""
    cells, n, digit = layout.grid.cells, layout.n, layout.digit
    span, return_gap = layout.grid.span(), layout.return_gap
    tail = digit - 1 if n > 1 else digit
    body = {(x, y): char for (x, y), char in cells.items() if 0 < y < digit}
    # The descent turns alongside the last gadget's return, outside its cells.
    body[_DESCENT, tail] = "R"
    body[_CLIMB, tail] = "R"
    body[1, _TABLE_ROWS + return_gap] = "+"
    rotated: dict[int, dict[int, str]] = {}
    for (x, y), char in body.items():
        rotated.setdefault(span - x, {})[y] = char
    prefix = _DIGIT[1:-1]  # Initial acc is already zero; clear after the entry turn.
    rail = max(tail + 1, len(prefix))
    rotated[0] = dict(enumerate(prefix)) | {rail: "R"}
    rotated.setdefault(1, {})[rail] = "S"
    rotated[span + 1] = {0: "R", rail: "R"}
    rotated.setdefault(span, {})[0] = "?"
    rotated.setdefault(span - _DESCENT, {})[0] = "!"
    return _render(rotated, span + 2)


def _clockwise_two_columns(table: str) -> str:
    """Index two inputs down one rail and accumulate the answer on the return."""
    n = _validate_truth_table(table)
    rows = [" R"]
    read = "." * _READS
    # Adding one to the first bit carries it into the second bit position;
    # the next read clears the low bit and supplies the second input.
    prefix = _DIGIT + read + ("+" + read if n == 2 else "")
    for index, char in enumerate(prefix):
        rows.append((";" if index == 0 else " ") + char)
    previous = 0
    for entry, bit in enumerate(table):
        delta = 2 + (int(bit) ^ previous)
        previous = int(bit)
        # A selected zero turns north; positive accumulated values pass all
        # earlier gates. Even padding preserves the telescoping answer parity.
        rows.extend(
            "+" + ("-" if entry and offset == 0 else " ") for offset in range(delta)
        )
        rows.append("!!")
    return "\n".join(row.rstrip() for row in rows)


def _balance(table: str) -> str:
    """Compare the lookup, its rotations, the two-column route and the strips."""
    inputs = _validate_truth_table(table)
    if constant_output(table) is not None:
        # The ring's 2W+2H-7 free cells fix W+H; W=A*H splits them.
        commands = _READS * inputs + len(_DIGIT) + int(table[0])
        width = max(2, ceil(CELL_ASPECT * (commands + 7) / (2 * CELL_ASPECT + 2)))
        rings = [_constant_ring(inputs, table[0], w) for w in (2, width)]
        return min(rings, key=balance_score)
    used = essential_inputs(table, inputs)
    lookup = _Lookup(table, inputs, used)
    default = lookup.flat
    rotated = lookup.render(max(1, grid_width(default) - 1))
    lean = lookup.render(max(1, grid_width(rotated) - 1))
    # Measured on random tables n=3..9: side against split is minimal at
    # k//3 (k essential inputs), k//3+1 guards the rounding.
    k = len(used)
    splits = {min(max(s, 1), k - 1) for s in (k // 3, k // 3 + 1)} - {0}
    return min(
        default,
        rotated,
        lean,
        lookup.render(1),
        *(_clockwise_banded(table, s, lookup=lookup) for s in sorted(splits)),
        key=balance_score,
    )


def clockwise_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table)
    return clockwise(request.table, request.width)
