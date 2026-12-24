"""Clockwise Boolean program generator: a flat indexed lookup on a ring.

One ``!`` per entry in a row of ``!``/``-`` pairs, a Horner-rule index (MSB
first) in the accumulator, and one doubling gadget per input (widths double
upward).  An ignored input's seven reads run just before the next indexed
input's, which overwrite the bit they leave; inputs past the last essential
one are read on the return rail after printing.  :func:`_diagram` races
it on area with each distinct subtable's two entries laid once a level:
narrow n=8 6,740 -> 1,134 cells, n=8 parity 1,370 -> 805; wrapped into bands
under a ``width`` (60: 12,348 -> 1,200) and raced in ``balance``.  Where the
leading inputs leave two tables, a strip finds which, merges its entries onto
two lanes and looks the rest up (:func:`_halves`), which may split again.
Equal subtables may merge in twos on the way to a shorter lookup
(:func:`_merged_rails`): ``a < b`` on six bits each 45,232 -> 18,220 cells.
Constants read
a full input rotation, clear the accumulator and emit the seven answer
bits on a closed two-column ring.  A ``width`` exceeded rotates the
program counterclockwise (two columns for n <= 2; otherwise the rail
width includes trailing ignored inputs).
``balance`` may instead split the table into strips the first inputs select
(:func:`_clockwise_banded`): n=8 random
272 -> 174 on a side, n=9 528 -> 270.  The default is
:func:`_clockwise_flat`, which lays the gadgets in one band
(five rows, ``5T + 8n + 4`` wide when every input is essential):
area ``25T + 40n + 20`` where the stack
costs ``(2T + 9n + 2)(2n + 15)`` ([ablations.flat_band]).

From four essential inputs, :func:`_four_lane` splits the doubling gadgets
across two bands and shares four westbound tail lanes (``00``, ``01``, ``10``,
``11``) for the last essential input: 11 rows, ``11T + 176`` cells from
``n = 6`` (484 and 616 at ``n = 4`` and 5).
Size:
    O(T) cells, T=2**n over all inputs; n=8 random 1847: 2,886 chars,
    n=10 random 1847: 10,982 chars, n=12 random 1847: 43,270 chars.
    Symmetric tables from two inputs count set bits in 10n² + 55n + 45 cells,
    and interchangeable inputs count by class (:func:`_count_rails`,
    [ablations.class_weights]) or by signed weight (:func:`_sum_rails`).
    Diagram: 7S + 7(n - t) - m + 15 wide, max(5, M + 3) rows, for S subtables
    below the root, M the most a level, m indexed inputs, t trailing;
    n=8 parity: 757 chars, n=8 and: 795 chars.
"""

from collections.abc import Iterator, Sequence
from functools import cached_property
from itertools import chain, pairwise
from math import ceil
from operator import mul
from typing import NamedTuple

from esolangs.generation.grid import grid_area, grid_width
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import CELL_ASPECT
from esolangs.generation.wrap import balance_score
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
    if len(used) == 1:
        # A projection's ring beats counting; every one-input table is symmetric.
        return _coordinate_ring(total, used[0], truth_table[0])
    best = None
    weighted = input_weights(truth_table, total)
    indexes = [_sum_rails(signed) for signed in signed_lookups(weighted)]
    if (classed := counted_lookup(weighted)) is not None:
        indexes.append(_count_rails(classed))
    # Counted over the essential inputs; the others read as the lookup's do.
    trailing = total - 1 - used[-1]
    reads = _head_widths(total, used)
    # The least span of rails: a sheet costs its area to draw.
    for indexed, rails in sorted(indexes, key=_span)[:1]:
        counted = _clockwise_flat(indexed, reads, trailing, rails)
        if width is None or grid_width(counted) <= width:
            best = counted
    if best is None or width is None:
        # Counting loses to the lanes at n=5 alone, 650 cells to 616.
        lookup = _Lookup(truth_table, total, used).render(width)
        best = min(best or lookup, lookup, key=lambda p: (grid_area(p), len(p)))
    reduced = read_at(truth_table, used, total)
    for halves in _halves(reduced, reads, trailing):
        if width is None or grid_width(halves) <= width:
            best = min(best, halves, key=lambda p: (grid_area(p), len(p)))
    shared = _diagram(truth_table, total, used, width, beat=grid_area(best))
    if shared is not None and (width is None or grid_width(shared) <= width):
        best = min(best, shared, key=lambda p: (grid_area(p), len(p)))
    merged = _merged(reduced, reads, trailing, grid_area(best), len(best))
    if merged is not None and (width is None or grid_width(merged) <= width):
        best = merged
    return best


def _constant_ring(inputs: int, bit: str, width: int = 2) -> str:
    """Place constant reads/output on a rectangular ring with three turns."""
    commands = "." * (_READS * inputs) + _DIGIT[:-1] + "+" * int(bit) + ";"
    return _command_ring(commands, width)


def _coordinate_ring(
    inputs: int, position: int, complement: str, width: int = 2
) -> str:
    """Print the selected bit before consuming the remaining input rotation."""
    commands = (
        _DIGIT
        + "." * (_READS * (position + 1))
        + "+" * int(complement)
        + ";"
        + "." * (_READS * (inputs - position - 1))
    )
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
        self.table, self.total = table, total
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

    def render(self, width: int | None) -> str:
        """Choose the flat, four-lane, or narrower stacked layout."""
        if width is None:
            best = self.flat
            if len(self.reads) >= 4:
                # The four-lane lookup beats flat from n=4 ([ablations.adjacent_lanes]).
                four = _four_lane(self.indexed, self.reads, self.trailing)
                best = min(best, four, key=lambda p: (grid_area(p), len(p)))
            return best
        flat = self.flat
        layout, program = self.stacked
        candidates = [_fit_width(self.table, layout, program, width)]
        if grid_width(flat) <= width:
            candidates.append(flat)
        if len(self.reads) >= 4:
            four = _four_lane(self.indexed, self.reads, self.trailing)
            if grid_width(four) <= width:
                candidates.append(four)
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


def _merged(
    table: str, reads: list[int], trailing: int, area: int, chars: int
) -> str | None:
    """Return the lookup of :func:`_merged_rails`, or None unless it is smaller.

    Its rows are sparse at small arities, where fewer than ``area`` cells may
    hold more than ``chars`` characters.
    """
    indexed, rails = _merged_rails(table)
    # Five rows of a rail's steps and two columns an entry.
    if 5 * (_span((indexed, rails)) + len(indexed)) >= area:
        return None
    program = _clockwise_flat(indexed, reads, trailing, rails)
    if grid_area(program) >= area or len(program) > chars:
        return None
    return program


def _span(indexed: tuple[str, list[list[int]]]) -> int:
    """The entries' count and the rails' span."""
    entries, rails = indexed
    return len(entries) + sum(map(_rail_span, rails))


def _sum_rails(signed: WeightedLookup) -> tuple[str, list[list[int]]]:
    """:func:`_count_rails` with a state a partial sum of signed weights."""
    states, rails, entries = [0], [], [0]
    for weight in filter(None, signed.weights):
        moves = (0, weight) if weight > 0 else (-weight, 0)
        entries = [state + move for state in states for move in moves]
        states = sorted({*entries})
        number = {state: at for at, state in enumerate(states)}
        rails.append(
            [2 * number[entry] + 1 - at % 2 for at, entry in enumerate(entries)]
        )
    del rails[-1]
    return "".join(signed.table[at] for at in entries), rails


def _count_rails(classed: WeightedLookup) -> tuple[str, list[list[int]]]:
    """Return the entries by last state and input, and each gadget's rail values.

    A state is a count a class, numbered in the order of its counts.  A read
    of b in state s leaves 2s + b, which the gadget turns into 2t + 1 for a
    next state t reached by a 0 and 2t reached by a 1.  The next read clears
    that low bit, so t's two arrivals merge, though no two entries leave one
    value on the rail.  Of the orders tried, one with each class counted
    slowest, the shortest rails win.
    """
    weights = [weight for weight in classed.weights if weight]
    classes = sorted({*weights}, reverse=True)
    found: list[tuple[int, str, list[list[int]]]] = []
    for slowest in classes:
        axes = [slowest, *(weight for weight in classes if weight != slowest)]
        states = [(0,) * len(axes)]
        rails: list[list[int]] = []
        for weight in weights:
            axis = axes.index(weight)
            pairs = [
                (state, (*state[:axis], state[axis] + 1, *state[axis + 1 :]))
                for state in states
            ]
            entries = [
                sum(map(mul, arrival, axes)) for pair in pairs for arrival in pair
            ]
            states = sorted({arrival for pair in pairs for arrival in pair})
            number = {state: at for at, state in enumerate(states)}
            rails.append(
                [
                    2 * number[arrival] + 1 - bit
                    for pair in pairs
                    for bit, arrival in enumerate(pair)
                ]
            )
        # The last read is answered by the table, not by a gadget.
        del rails[-1]
        indexed = "".join(classed.table[at] for at in entries)
        found.append((sum(map(_rail_span, rails)), indexed, rails))
    _, indexed, rails = min(found, key=lambda layout: layout[0])
    return indexed, rails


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


def _halves(indexed: str, reads: list[int], trailing: int) -> Iterator[str]:
    """Yield a strip that finds which of two tables the leading inputs leave.

    One a chain of splits, over the narrowest rails for each table.
    """

    def narrowest(table: str) -> tuple[str, list[list[int]]]:
        n = len(table).bit_length() - 1
        weighted = input_weights(table, n)
        found = [(table, _doubling(n)), *map(_sum_rails, signed_lookups(weighted))]
        if (classed := counted_lookup(weighted)) is not None:
            found.append(_count_rails(classed))
        return min(found, key=_span)

    for tables in split_chains(indexed, len(reads)):
        *leads, (entries, rails) = map(narrowest, tables)
        yield _clockwise_flat(entries, reads, trailing, rails, leads)


def _clockwise_flat(
    indexed: str,
    reads: list[int],
    trailing: int,
    rails: Sequence[Sequence[int]] | None = None,
    leads: Sequence[tuple[str, list[list[int]]]] = (),
) -> str:
    """Lay the gadgets in one two-row band, each east of the last: O(T) area.

    Gadget ``l`` returns west and climbs.  Instead of the next head above it,
    the pointer climbs one row more, runs east over the gadget's top, drops
    past its east end, turns back under it and climbs into the next head on
    the same two rows, so the stack of ``n`` gadget rows becomes one band.
    The digit run opens row 0.  Rows: 0 start and wire, 1-2 gadgets, 3 wire
    dip, 1-4 table.  Trailing inputs are read on the return row west of the
    table, or down a left rail when that stretch is too short.

    ``leads`` are the answers and rails of tables over the leading inputs.  The
    entries of each end on two lanes (:func:`_merge`), so its answer enters the
    next gadget as the state the first of the next rails gives that bit.
    """
    # A gadget doubles its entry's index by default.
    rails = rails or _doubling(len(reads))
    # Each table's gadgets, the reads of its last input, and the lanes it ends on.
    stages: list[tuple[list[tuple[int, Sequence[int]]], int, list[int]]] = []
    at = 0
    following = [*(found for _, found in leads[1:]), rails]
    for (answers, own), after in zip(leads, following, strict=False):
        found = own[at > 0 :]
        last = at + len(found)
        lanes = [after[0][int(bit)] // 2 for bit in answers]
        stages.append(([*zip(reads[at:last], found, strict=True)], reads[last], lanes))
        at = last + 1
    gadgets = list(zip(reads[at:-1], rails[at > 0 :], strict=True))
    # The table starts east of the digit run, every head and every gadget.
    corner = len(_DIGIT) - 1
    start = corner + reads[-1] + 3
    every = [*chain.from_iterable(found for found, _, _ in stages), *gadgets]
    start += sum(read + 3 + _rail_span(rail) for read, rail in every)
    start += sum(last + 5 + 2 * len(lanes) for _, last, lanes in stages)
    on_return = _READS * trailing < start
    top = 1 if on_return or not trailing else _READS * trailing - 1
    grid = _Grid()
    for i, char in enumerate(_DIGIT):
        grid.place(i, 0, char)
    grid.place(corner + 1, 0, "R")
    # The descent is column corner + 1; the U-turn closes under the first head.
    grid.place(corner + 1, top + 2, "R")
    grid.place(corner, top + 2, "R")

    for before, reading, lanes in stages:
        for count, values in before:
            corner = _place_gadget(grid, corner, top, count, values)
        grid.place(corner, top, "R")
        corner = _merge(grid, corner + 2, top, reading, lanes) - 2
        # The next head turns the pointer where the merge does.
        del grid.cells[corner, top]
    for count, values in gadgets:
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


def _four_lane(indexed: str, reads: list[int], trailing: int) -> str:
    """Two-band gadget lookup over ``n - 1`` inputs into four shared tail lanes.

    Each pair of entries shares one of four westbound lanes (``00``, ``01``,
    ``10``, ``11``) that read the last essential input once, print the
    selected bit, and merge onto column 0.  A lane can only join a climb that
    carries a nonzero value, which the row between two joins adds, so lanes
    ``01`` and ``11`` climb column 0 past ``00`` and ``10``, and those climb
    column 2 past ``01``, then turn round above the countdown to join column 0.
    The first band runs east on rows 0-2; the last gadget runs west under the
    lanes, turned half a turn, so its rail reads the next input and climbs
    straight into the countdown.
    """
    m = len(reads)
    grid = _Grid()
    corner = len(_DIGIT) - 1
    for i, char in enumerate(_DIGIT):
        grid.place(i, 0, char)
    top = 1
    grid.place(corner + 1, 0, "R")
    grid.place(corner + 1, top + 1, "R")
    grid.place(corner, top + 1, "R")
    for level in range(m - 3):
        corner = _place_gadget(
            grid, corner, top, reads[level], range(0, 4 << level, 2), compact=True
        )
    # The last gadget's rail runs on east to the descent instead of
    # turning into a head: the next head is the bottom band's.
    for cell in ((corner + 1, top - 1), (corner + 1, top + 1), (corner, top + 1)):
        del grid.cells[cell]
    band1_end = corner

    cd_row = top + 2
    # Each lane reads the trailing inputs after printing, west of its ``;``.
    tail = _READS * trailing
    climb_col = 7 + tail + reads[-1]
    cd_start = climb_col + 1
    half = 1 << (m - 1)

    # The last gadget, laid east from corner 0 on rows rail 0, head 1,
    # return 2, then turned half a turn into the rows under the lanes.
    band = _Grid()
    east = _place_gadget(band, 0, 1, reads[m - 3], range(0, 1 << (m - 1), 2))
    for cell in ((east + 1, 0), (east + 1, 3), (east, 3)):
        del band.cells[cell]
    descent = max(
        band1_end + 1, cd_start + 2 * half, east + 2 + reads[m - 2] + climb_col
    )
    rail_end = descent - climb_col
    band.place(rail_end, 0, "R")
    for k in range(reads[m - 2]):
        band.place(rail_end - 1 - k, 0, ".")
    rail_row = cd_row + 7
    for (x, y), char in band.cells.items():
        grid.place(descent - x, rail_row - y, char)
    for x, y in ((descent, top - 1), (climb_col, cd_row)):
        grid.place(x, y, "R")

    seen = [False] * 4
    for j in range(half):
        x = cd_start + 2 * j
        grid.place(x, cd_row, "!")
        if j + 1 < half:
            grid.place(x + 1, cd_row, "-")
        c = int(indexed[2 * j : 2 * j + 2], 2)
        ly = cd_row + 1 + c
        grid.place(x, ly, "!")
        if seen[c]:
            grid.place(x - 1, ly, "+")
        seen[c] = True

    # Column 2 turns round above the countdown, zeroed for its join.
    for x, y, char in (
        (2, cd_row - 1, "R"),
        (3, cd_row - 1, "R"),
        (3, cd_row, "R"),
        (1, cd_row, "S"),
        (0, cd_row, "!"),
    ):
        grid.place(x, y, char)
    for c in range(4):
        ly = cd_row + 1 + c
        # Each column's lowest lane needs no test, and the other column's "+"
        # is undone by the "S" west of it.
        if c % 2:
            grid.place(0, ly, "R" if c == 3 else "!")
            grid.place(1, ly, "S")
            if c == 1:
                grid.place(2, ly, "+")
        else:
            grid.place(0, ly, "+")
            grid.place(2, ly, "R" if c else "!")
            grid.place(3, ly, "S")
        for k in range(tail):
            grid.place(4 + k, ly, ".")
        grid.place(4 + tail, ly, ";")
        if c in (2, 3):
            grid.place(5 + tail, ly, "+")
        if c in (0, 3):
            grid.place(6 + tail, ly, "S")
        for k in range(reads[-1]):
            grid.place(7 + tail + k, ly, ".")
    return grid.render()


def _diagram(
    table: str,
    total: int,
    used: list[int],
    width: int | None = None,
    *,
    beat: int | None = None,
) -> str | None:
    """Lay the quasi-reduced diagram: one block per level, each east of the last.

    A block takes ``2c`` (``c`` its subtable's rank) on row ``top``, reads
    the input into the low bit and counts down a ``!``/``-`` row of two
    entries per subtable.  Each entry drops to its child's westbound lane,
    turning there on ``!``; a ``+`` west of each later join keeps the
    lane's earlier traffic passing.  Merging zeroes the difference a join
    needs, so each lane runs ``S`` and climbs to row ``top - 1``, where
    rank ``c`` joins ``2c`` increments west of the block's east loop: the
    accumulator rebuilds ``2c`` for the next block.  The last block prints
    like :func:`_clockwise_flat`'s table, on a return row under every lane.
    Past ``width`` the blocks wrap into bands: a band's exit drops down an
    east column, runs west under the next band and climbs column 1 into
    it.  None when the trailing reads outrun the return row, a block
    alone is too wide, or the area passes ``beat``: lanes times columns is
    quadratic on a random table, so a loser must not be drawn.
    """
    indexed = read_at(table, used, total)
    reads = _head_widths(total, used)
    trailing = total - used[-1] - 1
    m = len(used)
    ids = subtree_ids(indexed)
    # Each level's subtables by first occurrence: id -> its first chunk.
    first: list[dict[int, int]] = []
    for row in ids:
        level: dict[int, int] = {}
        for k, node in enumerate(row):
            level.setdefault(node, k)
        first.append(level)
    order = [list(level) for level in first]
    rank = [{node: i for i, node in enumerate(level)} for level in order]
    sizes = [len(level) for level in order]
    spans = [3 * sizes[d + 1] + reads[d] + 4 * sizes[d] - 1 for d in range(m - 1)]
    spans.append(reads[-1] + 4 * sizes[m - 1] - 1)
    corner = len(_DIGIT) - 1
    bands = _bands(spans, corner + 2, width)
    if bands is None:
        return None
    # A band's rows reach its deepest lane, and at least the loop's row.
    depth = [max([2] + [sizes[d + 1] for d in band if d + 1 < m]) for band in bands]
    if beat is not None:
        # The last band's return row, and a wrapped band's drop column.
        rows = sum(depth) + (3 if len(bands) == 1 else 3 * len(bands))
        columns = corner + 2 + sum(spans) if len(bands) == 1 else width - 1  # type: ignore[operator]
        if rows * columns > beat:
            return None
    grid = _Grid()
    for i, char in enumerate(_DIGIT):
        grid.place(i, 0, char)
    top = 1
    for x, y in ((corner + 1, 0), (corner + 1, top + 2), (corner, top + 2)):
        grid.place(x, y, "R")
    grid.place(corner, top, "R")
    p = corner + 2
    for b, band in enumerate(bands):
        if b:
            # Drop from the last band's exit, run west under this band and
            # climb column 1 into it; drops alternate so corridors cross them.
            above, top = top, top + depth[b - 1] + (2 if b == 1 else 3)
            drop, corridor = width - 1 - b % 2, top + depth[b] + 1  # type: ignore[operator]
            for x, y in ((drop, above), (drop, corridor), (1, corridor), (1, top)):
                grid.place(x, y, "R")
            p = 2
        for d in band:
            if d < m - 1:
                p = _diagram_level(grid, p, top, reads[d], order, first, rank, ids, d)
    # The return row runs under the last band and the corridor into it.
    ret = top + depth[-1] + (2 if len(bands) > 1 else 1)
    for i in range(reads[-1]):
        grid.place(p + i, top, ".")
    start = p + reads[-1]
    if _READS * trailing >= start:
        return None
    bits = [ids[m][2 * first[m - 1][node] + x] for node in order[m - 1] for x in (0, 1)]
    for entry, bit in enumerate(bits):
        col = start + 2 * entry
        grid.place(col, top, "!")
        if bit:
            grid.place(col, top + 1, "+")
        grid.place(col, top + 2, ";")
        grid.place(col, ret, "?" if bit else "!")
        if entry + 1 < len(bits):
            grid.place(col + 1, top, "-")
        if entry:
            grid.place(col - 1, ret, "S" if bits[entry - 1] else "+")
    grid.place(0, ret, "R")
    for col in range(1, _READS * trailing + 1):
        grid.place(col, ret, ".")
    return grid.render()


def _bands(spans: list[int], start: int, width: int | None) -> list[list[int]] | None:
    """Split blocks of the given spans into bands; None if one alone is too wide.

    Wrapping keeps every block off the two drop columns at the east edge.
    """
    if width is None or start + sum(spans) <= width:
        return [list(range(len(spans)))]
    bands: list[list[int]] = [[]]
    p = start
    for d, span in enumerate(spans):
        if p + span > width - 2:
            if not bands[-1] or 2 + span > width - 2:
                return None
            bands.append([])
            p = 2
        bands[-1].append(d)
        p += span
    return bands


def _diagram_level(
    grid: _Grid,
    p: int,
    top: int,
    reads: int,
    order: list[list[int]],
    first: list[dict[int, int]],
    rank: list[dict[int, int]],
    ids: tuple[tuple[int, ...], ...],
    d: int,
) -> int:
    """Lay level ``d``'s block from column ``p``; return the next block's column."""
    chunks = [first[d][node] for node in order[d]]
    lanes = [rank[d + 1][ids[d + 1][2 * k + bit]] for k in chunks for bit in (0, 1)]
    return _merge(grid, p, top, reads, lanes)


def _merge(grid: _Grid, p: int, top: int, reads: int, lanes: list[int]) -> int:
    """Send entry ``i`` out with twice ``lanes[i]``; return the next column."""
    below = max(lanes) + 1
    climbs = [p + 3 * (below - 1 - c) for c in range(below)]
    x = p + 3 * below - 2
    for i in range(reads):
        grid.place(x + i, top, ".")
    start = x + reads
    entries = len(lanes)
    joins: list[list[int]] = [[] for _ in range(below)]
    for j, child in enumerate(lanes):
        col = start + 2 * j
        grid.place(col, top, "!")
        if j + 1 < entries:
            grid.place(col + 1, top, "-")
        grid.place(col, top + 1 + child, "!")
        joins[child].append(col)
    for c, cols in enumerate(joins):
        lane = top + 1 + c
        for col in cols[1:]:
            grid.place(col - 1, lane, "+")
        grid.place(climbs[c] + 1, lane, "S")
        grid.place(climbs[c], lane, "R")
        grid.place(climbs[c], top - 1, "!")
        if c:
            grid.place(climbs[c] + 1, top - 1, "+")
            grid.place(climbs[c] + 2, top - 1, "+")
    east = start + 2 * entries
    for x, y in ((east, top - 1), (east, top + 1), (east - 1, top + 1)):
        grid.place(x, y, "R")
    grid.place(east - 1, top, "R")
    return east + 1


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


def _balance(table: str, default: str | None = None) -> str:
    """Compare the lookup, its rotations, the two-column route and the strips."""
    inputs = _validate_truth_table(table)
    used = essential_inputs(table, inputs)
    if len(used) <= 1:
        if default is None:
            default = (
                _coordinate_ring(inputs, used[0], table[0])
                if used
                else _constant_ring(inputs, table[0])
            )
        commands = _READS * inputs + len(_DIGIT) + int(table[0]) + bool(used)
        # The ring's 2W+2H-7 free cells fix W+H; W=A*H splits them.
        width = max(2, ceil(CELL_ASPECT * (commands + 7) / (2 * CELL_ASPECT + 2)))
        ring = (
            _coordinate_ring(inputs, used[0], table[0], width)
            if used
            else _constant_ring(inputs, table[0], width)
        )
        return min(default, ring, key=balance_score)
    lookup = _Lookup(table, inputs, used)
    if default is None:
        default = lookup.flat
    rotated = lookup.render(max(1, grid_width(default) - 1))
    lean = lookup.render(max(1, grid_width(rotated) - 1))
    # Measured on random tables n=3..9: side against split is minimal at
    # k//3 (k essential inputs), k//3+1 guards the rounding.
    k = len(used)
    splits = {min(max(s, 1), k - 1) for s in (k // 3, k // 3 + 1)}
    best = min(
        default,
        rotated,
        lean,
        lookup.render(1),
        *(_clockwise_banded(table, s, lookup=lookup) for s in sorted(splits)),
        key=balance_score,
    )
    halves = _halves(lookup.indexed, lookup.reads, lookup.trailing)
    best = min([best, *halves], key=balance_score)
    # Wrapping only adds rows, so a diagram twice the area cannot square up.
    whole = _diagram(table, inputs, used, beat=2 * grid_area(best))
    if whole is None:
        return best
    wrapped = (_diagram(table, inputs, used, w) for w in _wrap_widths(table, used))
    return min(
        best,
        whole,
        *(program for program in wrapped if program is not None),
        key=balance_score,
    )


def _wrap_widths(table: str, used: list[int]) -> list[int]:
    """Each width that fits some run of blocks into one band exactly.

    The band split only changes at these widths, so they cover every
    wrapped diagram.
    """
    total = len(table).bit_length() - 1
    reads = _head_widths(total, used)
    sizes = [len(set(row)) for row in subtree_ids(read_at(table, used, total))]
    m = len(used)
    spans = [3 * sizes[d + 1] + reads[d] + 4 * sizes[d] - 1 for d in range(m - 1)]
    spans.append(reads[-1] + 4 * sizes[m - 1] - 1)
    widths = set()
    for i in range(m):
        run = len(_DIGIT) + 1 if i == 0 else 2
        for span in spans[i:]:
            run += span
            widths.add(run + 2)
    return sorted(widths)


def clockwise_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    if request.balance:
        return _balance(request.table)
    return clockwise(request.table, request.width)
