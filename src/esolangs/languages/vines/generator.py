"""Vines Boolean program generator: a memory table and a hex-addressed read.

Writer vines, value ``F``, climb the table in columns side by side, so one
newline serves them all: ``b`` or ``d`` steps to the next cell and ``@``
writes ``F`` where the row's bit is 1.  Each pair starts from one cell, one
column going up and one down; ``^`` nudges set the cell from its hex digits
and a branch makes the pair.  Memory stems size the plane at T + 2 cells.
Each input is a seed, ``0`` or ``F``; four rows of ``<`` and ``>`` leaves turn
it into its bit of the address, and the bits of one hex digit fold into one
vine by merges (NOR) and ``o``.  The digit vines run diagonally to the reader
column, high digit first, where ``^`` appends each to the reader's pointer;
the reader then blooms its cell with ``*`` and writes it to the last cell
(``q d @``).  Where the climb outlasts the read, the second generation reads
the whole table and the third changes nothing: the run halts with the answer
in the last cell.  The complement's layout, ``o`` NOTting the read, races it.

A table that a machine of at most 15 states answers, reading the inputs in
order or their halves in step, from either end
(:mod:`esolangs.generation.machine`), also races a walk.  The inputs and the
machine's moves are written to cells of their own; one vine carries the state,
a hex digit, and at each input reads its next state from the cell that the two
address, seven rows of three characters an input.  Where the table is by a
weighted sum, an input is walked once a unit of its weight and the state counts
(12 inputs weighing 1 to 3 past half: 8,762 -> 1,138 chars).

Where each input leaves at most sixteen distinct subtables, a walk may instead
have a table of moves for each (:func:`_levels_grid`; three ranges at n=12:
8,671 -> 2,140 chars).

Where the table is parts xored, one plane holds a small table for each and
the reads run in turn, each one's vine the next's first input (three tables of
six inputs: 9,455 chars).

Size:
    lookup: about 1.5 chars a row (``b`` and ``@`` per 1 bit) and a newline
    per row of columns, plus O(n^2) for the digits; n=4 parity: 201 chars.
    walk: about 42 chars an input and 20 a state; n=12 a < b: 644 chars.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Iterator, Sequence

from esolangs.generation.helpers import _validate_truth_table, subtable_levels
from esolangs.generation.machine import Machine, machines
from esolangs.generation.projection import (
    counted_lookups,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.machine import coded, writes

_INPUT = InputSlot(1, PAIR)
#: Weights of a hex digit's inputs, in input order: neighbours then never need
#: the leaf column between them on the same row.
_ORDER = (2, 3, 0, 1)

type _Grid = dict[tuple[int, int], str]


def _put(grid: _Grid, row: int, col: int, ch: str) -> None:
    assert (row, col) not in grid
    grid[row, col] = ch


def _pairs(k: int) -> int:
    """Return the pairs of writer columns: a pair costs width, saves height."""
    return 1 << max(0, (k - 5) // 3)


def _starts(k: int) -> list[tuple[int, str, int]]:
    """Return each nudged pair's seed column, start cell in hex and branch row."""
    pairs, column, out = _pairs(k), 3, []
    for i in range(1, pairs):
        digits = format((i << k) // pairs, "X")
        nudged = 2 if len(digits) == 1 else len(digits) + 2
        out.append((column, digits, nudged + column - (2 * i + 1)))
        column += len(digits) + 1
    return out


def _climb(
    grid: _Grid, row: int, col: int, bits: str, step: str, *, lead: int, guard: int = 0
) -> None:
    """Write F at each 1 of ``bits``, ``lead`` steps before the first.

    No ``@`` sits on row ``guard``: a branch arriving beside it would enter it.
    """
    pending = lead
    for bit in bits:
        if bit == "1":
            for ch in step * pending + "|" * (row + pending == guard) + "@":
                _put(grid, row, col, ch)
                row += 1
            pending = 0
        pending += 1


def _nudge(grid: _Grid, column: int, digits: str) -> int:
    """Append ``digits`` to an F vine's pointer; return the row above."""
    for c, ch in enumerate("F" + digits, column):
        _put(grid, 0, c, ch)
    _put(grid, 1, column, "^")
    rest = len(digits) - 1
    if not rest:
        return 2
    # A slanting first character would be a memory stem.
    for j in range(rest):
        _put(grid, 1, column + 2 + j, "|")
        _put(grid, 2, column + 1 + j, "\\")
    _put(grid, 2, column, "|")
    for row in range(3, 3 + rest):
        _put(grid, row, column, "^")
        for j in range(rest - row + 2):
            _put(grid, row, column + 1 + j, "\\")
    return 3 + rest


def _writers(grid: _Grid, table: str, k: int) -> int:
    """Grow the writer columns; return the first column clear of their seeds."""
    starts = _starts(k)
    span = len(table) // _pairs(k)
    guards = [branch + 1 for _, _, branch in starts] + [0]
    up, down = (span + 1) // 2, span // 2
    _put(grid, 0, 0, "F")
    _put(grid, 0, 1, "F")
    _climb(grid, 1, 1, table[:up], "b", lead=0, guard=guards[0])
    # The last two cells are the spare one and the answer's.
    _climb(grid, 1, 0, table[::-1][:down], "d", lead=3)
    for i, (column, digits, branch) in enumerate(starts, 1):
        row, col = _nudge(grid, column, digits), 2 * i + 1
        for j in range(column - col):
            _put(grid, row + j, column - 1 - j, "\\")
        _put(grid, branch, col, "|")
        _put(grid, branch, col - 1, "\\")
        # Buds take only a straight vine.
        _put(grid, branch + 1, col - 1, "|")
        cell = int(digits, 16)
        above, below = table[cell : cell + up], table[cell - down : cell][::-1]
        _climb(grid, branch + 1, col, above, "b", lead=0, guard=guards[i])
        _climb(grid, branch + 2, col - 1, below, "d", lead=1)
    return starts[-1][0] + len(starts[-1][1]) + 1 if starts else 3


def _weights(k: int) -> list[list[int]]:
    """Return the essential inputs' address weights by hex digit, high first."""
    return [
        [low + p for p in _ORDER if low + p < k]
        for low in range((k - 1) // 4 * 4, -1, -4)
    ]


def _sow(
    grid: _Grid,
    seeds: list[tuple[str, tuple[int, int] | None]],
    k: int,
    reader: int,
    base: int = 1,
) -> tuple[list[int], list[list[int]]]:
    """Sow ``seeds`` right of ``reader``; return their columns and bit vines.

    Each is its seed and its digit and bit in it, None for an ignored one;
    an empty seed is a vine arriving on row ``base``, where the leaves start.
    An ignored input's seed, under a leaf or nothing, stops at once.
    """
    inputs: list[int] = []
    columns: list[list[int]] = []
    # The next column free of seeds, and the next clear of the last bit's leaves.
    free, x = reader + 1, reader + 2
    for seed, place in seeds:
        if place is None:
            inputs.append(free)
            _put(grid, 0, free, seed)
            free += 1
            continue
        digit, position = place
        if digit == len(columns):
            x += digit > 0
            columns.append([])
        x = max(x, free)
        inputs.append(x)
        columns[-1].append(x)
        if seed:
            _put(grid, 0, x, seed)
            for row in range(1, base):
                _put(grid, row, x, "|")
        side, leaf = (1, ">") if position < 2 else (-1, "<")
        for row in range(_shifted(k)):
            _put(grid, base + row, x, "|")
            if row < 3:
                _put(grid, base + row, x + side, leaf)
        if position in (1, 2):
            _put(grid, base + 3, x - side, "<" if position == 1 else ">")
        free, x = x + 1, x + 2
    return inputs, columns


def _places(k: int) -> list[tuple[int, int]]:
    """Return each column's digit and bit in it, in :func:`_weights` order."""
    return [(d, w % 4) for d, ws in enumerate(_weights(k)) for w in ws]


def _read(grid: _Grid, digits: list[tuple[int, int]], reader: int, top: int = 1) -> int:
    """Run the digit vines into the reader column; return the row above."""
    rise = max((row for _, row in digits), default=top)
    # Parallel diagonals to the reader, each arriving a row after the last.
    for start, low in digits:
        for row in range(low, rise):
            _put(grid, row, start, "|")
        arrival = rise + start - reader - 1
        for j in range(start - reader - 1):
            _put(grid, rise + j, start - 1 - j, "\\")
        for row in range(top, arrival):
            _put(grid, row, reader, "|")
        _put(grid, arrival, reader, "^")
        top = arrival + 1
    return top


def _shifted(k: int) -> int:
    """Return the rows of leaves: three to one end, one back for the middle bits."""
    return min(k, 1) * 3 + (k > 1)


def _grow(grid: _Grid, row: int, at: int, to: int, ch: str = "") -> None:
    """Put the character taking a vine from point ``at`` to ``to`` on ``row``."""
    path = "/" if to > at else "\\" if to < at else "|"
    _put(grid, row, min(at, to), ch or path)


def _fold(grid: _Grid, xs: list[int], row: int) -> tuple[int, int]:
    """OR the bit vines: pairs merge (NOR), and ``o`` rides their way together.

    Return the digit vine's point and the row above its fold.
    """
    # Ignored inputs' seeds may part the bits: slant them back to every other.
    ends = [xs[0] + 2 * j for j in range(len(xs))]
    slant = max(x - end for x, end in zip(xs, ends, strict=True))
    # A straight row follows, as / right after a backslash is a crease.
    slant += slant > 0
    for x, end in zip(xs, ends, strict=True):
        for j in range(slant):
            _grow(grid, row + j, max(x - j, end), max(x - j - 1, end))
    row, x = row + slant, xs[0]
    if len(xs) == 1:
        return x, row
    # Each vine's points by row; a merge leaves one vine, which o inverts.
    paths: dict[int, list[tuple[int, ...]]] = {
        2: [(x, x + 1), (x + 2, x + 1)],
        3: [(x, x + 1, x + 2), (x + 2, x + 1), (x + 4, x + 4, x + 3, x + 3)],
        4: [(x, x + 1, x + 2), (x + 2, x + 1), (x + 4, x + 5, x + 4), (x + 6, x + 5)],
    }
    for path in paths[len(xs)]:
        for j, (at, to) in enumerate(itertools.pairwise(path)):
            _grow(grid, row + j, at, to)
    if len(xs) == 2:
        _grow(grid, row + 1, x + 1, x + 1, "o")
        return x + 1, row + 2
    _grow(grid, row + 2, x + 2, x + 3, "o")
    if len(xs) == 4:
        _grow(grid, row + 2, x + 4, x + 3, "o")
    _grow(grid, row + 3, x + 3, x + 3, "o")
    return x + 3, row + 4


def _grid(truth_table: str, *, invert: bool = False) -> tuple[_Grid, list[int]]:
    """Return the characters by (row above the ground, column) and input columns.

    ``invert`` writes the complement table and NOTs the read (``o`` above
    ``*``), so a table of mostly ones writes few cells.
    """
    n = _validate_truth_table(truth_table)
    if invert:
        truth_table = truth_table.translate(str.maketrans("01", "10"))
    essential = essential_inputs(truth_table, n)
    k = len(essential)
    # Address bit w reads the essential input of weight w.
    weights = [w for digit in _weights(k) for w in digit]
    ranked = sorted(zip(weights, essential, strict=True), reverse=True)
    table = read_at(truth_table, [i for _, i in ranked], n)
    grid: _Grid = {}
    # A column clear: a stem's vine would enter an @ beside it.
    col = _writers(grid, table, k) + 1
    for digit in format(len(table) // 2 + 1, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    reader = col - 1
    _put(grid, 0, reader, "0")
    place = dict(zip(essential, _places(k), strict=True))
    seeds = [("0", place.get(i)) for i in range(n)]
    inputs, columns = _sow(grid, seeds, k, reader)
    digits = [_fold(grid, xs, _shifted(k) + 1) for xs in columns]
    top = _read(grid, digits, reader)
    for row, ch in enumerate("*oqd@" if invert else "*qd@", top):
        _put(grid, row, reader, ch)
    return grid, inputs


def _placed(sizes: list[int]) -> tuple[int, list[tuple[set[int], set[int]]]]:
    """Return the address bits and each earlier table's free and set bits.

    The last table takes the low addresses.  Every other one leaves free the
    bit its arriving vine lands on, the first :func:`_weights` names, and the
    lowest others; its set bits are the least that clear the tables placed.
    """
    for k in itertools.count(max(sizes) + 1):
        lead = _weights(k)[0][0]
        others = [w for w in range(k) if w != lead]
        # Each table's fixed bits and their values.
        taken = [dict.fromkeys(range(sizes[-1], k), 0)]
        found = []
        for size in sizes[:-1]:
            free = {lead, *others[: size - 1]}
            fixed = [w for w in range(k) if w not in free]
            for code in range(1, 1 << len(fixed)):
                values = {w: code >> j & 1 for j, w in enumerate(fixed)}
                if all(
                    any(values.get(w, bit) != bit for w, bit in other.items())
                    for other in taken
                ):
                    taken.append(values)
                    found.append((free, {w for w in fixed if values[w]}))
                    break
            else:
                break
        else:
            return k, found
    raise AssertionError


def _chained_grid(
    tables: tuple[str, ...], *, invert: bool, last: bool
) -> tuple[_Grid, list[int]] | None:
    """Return one plane holding every table, read by a vine each in turn.

    The last sits at address 0, the others above it, their fixed address bits
    seeds sown as ``F``.  Of two, the first's are all the high bits where
    ``last`` puts it at the plane's end, else the top one; a longer chain's
    are :func:`_placed`'s.  Each read's vine branches into the next reader
    and that table's first input.
    """
    arity = [len(table).bit_length() - 1 for table in tables]
    used = [essential_inputs(t, m) for t, m in zip(tables, arity, strict=True)]
    if not all(used) or any(ess[0] != 0 for ess in used[1:]):
        return None
    sizes = [len(ess) for ess in used]
    if len(tables) == 2:
        a, k = sizes[0], max(sizes) + 1
        places = [(set(range(a)), set(range(a, k)) if last else {k - 1})]
    else:
        k, places = _placed(sizes)
    b = sizes[-1]
    places.append((set(range(b)), set()))
    plane = ["0"] * (1 << k)
    holds: list[dict[int, int]] = []
    for at, (free, ones) in enumerate(places):
        columns_of = _weights(b if at == len(tables) - 1 else k)
        weights = [w for digit in columns_of for w in digit if w in free]
        holds.append(dict(zip(weights, used[at], strict=True)))
        ranked = sorted(zip(weights, used[at], strict=True), reverse=True)
        out = read_at(tables[at], [i for _, i in ranked], arity[at])
        for index, bit in enumerate(out):
            address = sum(1 << w for w in ones)
            for j, (w, _) in enumerate(reversed(ranked)):
                address |= (index >> j & 1) << w
            plane[address] = bit if not invert else "10"[int(bit)]
    table = "".join(plane)

    grid: _Grid = {}
    col = _writers(grid, table, k) + 1
    for digit in format(len(table) // 2 + 1, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    reader = col - 1
    _put(grid, 0, reader, "0")
    inputs: list[int] = []
    base = row = 1
    for at, ((_, ones), owned) in enumerate(zip(places, holds, strict=True)):
        bits = b if at == len(tables) - 1 else k
        seeds: list[tuple[str, tuple[int, int] | None]] = []
        sown: list[bool] = []
        held = 0
        flat = (w for digit in _weights(bits) for w in digit)
        for w, spot in zip(flat, _places(bits), strict=True):
            if w not in owned:
                seeds.append(("F" if w in ones else "0", spot))
                sown.append(False)
                continue
            # Ignored inputs keep their place in the ground line's order.
            seeds += [("0", None)] * (owned[w] - held)
            sown += [True] * (owned[w] - held)
            # A later table's first input is the arriving vine.
            arrives = at > 0 and owned[w] == 0
            seeds.append(("" if arrives else "0", spot))
            sown.append(not arrives)
            held = owned[w] + 1
        seeds += [("0", None)] * (arity[at] - held)
        sown += [True] * (arity[at] - held)
        columns_x, columns = _sow(grid, seeds, bits, reader, base)
        inputs += [x for x, kept in zip(columns_x, sown, strict=True) if kept]
        digits = [_fold(grid, xs, base + _shifted(bits)) for xs in columns]
        if at:
            # The arriving vine stands where ``_sow`` puts its first column.
            assert columns_x[0] == reader + 2
            _put(grid, base, reader, "|")
            _put(grid, base + 1, reader, "q")
        row = _read(grid, digits, reader, base + 2 if at else 1)
        if at == len(tables) - 1:
            break
        for ch in "*o" if invert else "*":
            _put(grid, row, reader, ch)
            row += 1
        # The branch point, two clear of this lookup's columns.
        fork = max(*columns_x, reader) + 3
        for j in range(fork - reader):
            _put(grid, row + j, reader + j, "/")
        row += fork - reader
        _put(grid, row, fork, "|")
        _put(grid, row + 1, fork - 1, "\\")
        _put(grid, row + 1, fork, "/")
        base = row + 2
        reader = fork - 1
    for down, ch in enumerate("*oqd@" if invert else "*qd@", row):
        _put(grid, down, reader, ch)
    return grid, inputs


def _chained_layouts(truth_table: str) -> Iterator[TemplateLayout]:
    """Yield the layouts of each split of the inputs into a chain of lookups."""
    n = _validate_truth_table(truth_table)
    for tables in split_chains(truth_table, n):
        ends = (False, True) if len(tables) == 2 else (False,)
        for invert, last in itertools.product((False, True), ends):
            drawn = _chained_grid(tables, invert=invert, last=last)
            if drawn is not None:
                yield _drawn(*drawn)


def _stamp(grid: _Grid, row: int, col: int, *lines: str) -> None:
    """Draw ``lines`` upward from ``row``, spaces left clear."""
    for up, line in enumerate(lines):
        for right, ch in enumerate(line):
            if ch != " ":
                _put(grid, row + up, col + right, ch)


#: The rows an input costs the walk, bottom first.  The left vine copies itself
#: and nudges the copy's pointer by its own value, the state, then by the
#: input the right vine read; ``*`` is the next state.  Both vines stand clear
#: again after ``q`` and a slant, the right one a cell on.
_STEP = ("\\||", "^\\|", "^ b", "* *", "q |", "/ |", " ||")
#: The same where the right vine skips the cells a state's row keeps.
_SKIP = (*_STEP[:4], "q b", "/ b", " |b")
#: The same where the next step reads this input again.
_AGAIN = (*_STEP[:2], "^ |", *_STEP[3:])
#: The digit an answer sits at in its state's row.
_ANSWER = 14


def _machine_grid(
    n: int,
    order: list[int],
    found: Machine,
    *,
    invert: bool,
    weights: Sequence[int] = (),
) -> tuple[_Grid, list[int]]:
    """Draw a walk of the inputs ``order`` by ``found``, and the input columns.

    Row ``s`` of sixteen cells is state ``s``'s: its moves on 0 and F at those
    digits, its answer at E and stored inputs at 1 to 13.  One generation
    fills the plane, the next walks it.  ``invert`` stores the complement's
    answers and NOTs the last read.  An input of ``weights`` is walked so many
    times, by its complement where that is negative.
    """
    weights = weights or [1] * len(order)
    grid: _Grid = {}
    _stamp(grid, 0, 1, f"{found.start:X}0", "|b", "|*")
    row = 3
    for i, weight in enumerate(weights, 1):
        for left in range(abs(weight) - 1, -1, -1):
            step = _AGAIN if left else _STEP if (i + 1) % 13 else _SKIP
            _stamp(grid, row, 0, *step)
            row += len(step)
    # The last cell walked holds E, so the last read is the answer's.
    tail = "*oqd@" if invert else "*qd@"
    _stamp(grid, row, 0, "\\||", "^\\", "^", *tail)
    # The cells walked, as a state's row and a digit.
    place = {i: divmod(at, 13) for at, i in enumerate([*order, n])}
    negated = {i for i, weight in zip(order, weights, strict=True) if weight < 0}
    col = 3
    inputs: list[int] = []
    for i in range(n + 1):
        inputs.append(col)
        if i not in place:
            _put(grid, 0, col, "0")
            col += 1
            continue
        high, low = place[i]
        seed = "0" if i < n else f"{_ANSWER:X}"
        more = "o@" if i in negated else "@"
        col = _store(grid, col, seed, high, low + 1, more)
    constant = inputs.pop()
    assert grid[0, constant] == f"{_ANSWER:X}"
    for value, state, zero, one in writes(found):
        if zero:
            col = _store(grid, col, f"{value:X}", state, 0, "@" + "d@" * one)
        else:
            col = _store(grid, col, f"{value:X}", state - 1, 15)
    for state, answer in enumerate(found.answers):
        if answer is not None and answer != invert:
            col = _store(grid, col, "F", state, _ANSWER)
    _stamp(grid, 0, col, " 80", "\\\\")
    return grid, inputs


def _store(
    grid: _Grid, col: int, value: str, high: int, low: int, more: str = "@"
) -> int:
    """Write ``value`` to cell ``16 * high + low``; return the next free column."""
    if high:
        _stamp(grid, 0, col, f"{value}{high:X}{low:X}", "^ |", "|\\", "^", *more)
        return col + 3
    _stamp(grid, 0, col, f"{value}{low:X}", "^", *more)
    return col + 2


#: A state is a hex digit, and one digit is no state.
_STATES = 15


def _machine_layouts(truth_table: str, least: int) -> Iterator[TemplateLayout]:
    """Yield the machines' and counters' layouts, unless none can be under ``least``."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    k = len(essential)
    # Three characters and a newline a row, less the slants' trailing blanks.
    if not 0 < k < 13 * _STATES or 27 * k >= least:
        return
    for order, found in machines(read_at(truth_table, essential, n), k, _STATES):
        walk = [essential[i] for i in order]
        invert = 2 * found.answers.count(True) > len(found.answers)
        yield _drawn(*_machine_grid(n, walk, coded(found), invert=invert))
    # A counter takes more steps than inputs, and moves for two states.
    if 28 * (k + 1) >= least:
        return
    projected = input_weights(truth_table, n)
    lookups = [*counted_lookups(projected), *signed_lookups(projected)]
    for lookup in dict.fromkeys(lookups):
        counter = _counter(lookup.table)
        steps = sum(map(abs, lookup.weights))
        if counter is None or steps == k or 28 * steps >= least:
            continue
        # Counted over the essential inputs, in order.
        weights = [lookup.weights[i] for i in essential]
        invert = 2 * counter.answers.count(True) > len(counter.answers)
        yield _drawn(
            *_machine_grid(n, essential, coded(counter), invert=invert, weights=weights)
        )


def _counter(table: str) -> Machine | None:
    """Return the machine counting to where ``table`` ends or repeats, or None.

    A state is a count of ones: the last loops where the rest of the table is
    one answer, or goes back to an earlier state where it repeats from there.
    """
    for states in range(2, min(_STATES, len(table)) + 1):
        for back in range(states):
            turn = states - back
            if table[back:].startswith(table[back + turn :]):
                moves = tuple(range(states)), (*range(1, states), back)
                return Machine(moves, tuple(bit == "1" for bit in table[:states]), 0)
    return None


#: The rows an input costs the walk of :func:`_levels_grid`, bottom first.  The
#: left vine points at the input it holds.  A copy of it nudges its pointer by
#: that bit, then by the state on the right, and reads the next state.
_LEVEL = (" \\||", "\\|||", "|^\\", "b^", "**", "//", " //", "  ||")


def _levels(table: str) -> tuple[list[list[list[tuple[int, int]]]], list[bool]] | None:
    """Return each input's moves on 0 and on 1, and the last states' answers.

    A move is a state and the next one, a state being a distinct subtable: the
    one most moves reach is 0, which none need write.  None if a level has more
    states than a hex digit.
    """
    levels, leaves = subtable_levels(table)
    if len(levels) > 15 or max(map(len, levels)) > 16:
        return None
    moves = []
    code = {0: 0}
    for level in levels:
        reached = Counter(to for pair in level for to in pair).most_common()
        after = {to: i for i, (to, _) in enumerate(reached)}
        moves.append(
            [
                [(code[state], after[pair[bit]]) for state, pair in enumerate(level)]
                for bit in (0, 1)
            ]
        )
        code = after
    return moves, [bool(leaves[to]) for to in code]


def _levels_grid(
    n: int, order: list[int], table: str
) -> tuple[_Grid, list[int]] | None:
    """Draw a walk of the inputs ``order`` with a table of moves for each.

    Cell ``i`` holds the ``i``th input walked, and cell ``i b s``, three hex
    digits, where bit ``b`` takes state ``s``.  The last moves are to F for the
    rarer answer and else 0, NOTed where the rarer is 0.
    """
    if (found := _levels(table)) is None:
        return None
    moves, answers = found
    invert = answers[0]
    grid: _Grid = {}
    _stamp(grid, 0, 2, "00", "b|", "*|")
    row = 3
    # The last read is the answer's: no slant takes it to a next step.
    for step in (*[_LEVEL] * (len(order) - 1), _LEVEL[:5]):
        _stamp(grid, row, 0, *step)
        row += len(step)
    _stamp(grid, row, 1, *("oqd@" if invert else "qd@"))
    place = {i: at for at, i in enumerate(order, 1)}
    col = 4
    inputs: list[int] = []
    for i in range(n):
        inputs.append(col)
        if i in place:
            col = _store(grid, col, "0", 0, place[i])
        else:
            _put(grid, 0, col, "0")
            col += 1
    vines: list[tuple[str, str]] = []
    for at, halves in enumerate(moves, 1):
        for bit, half in enumerate(halves):
            cells: dict[int, list[int]] = {}
            for state, to in half:
                if to:
                    cells.setdefault(15 if at == len(moves) else to, []).append(state)
            for value, states in cells.items():
                states.sort()
                climb = "".join(
                    "b" * (state - below) + "@"
                    for below, state in itertools.pairwise([states[0], *states])
                )
                vines.append((f"{value:X}{at:X}{'0F'[bit]}{states[0]:X}", climb))
    # The tall ones first: the rows above the others end sooner.
    for seed, climb in sorted(vines, key=lambda vine: -len(vine[1])):
        top = _nudge(grid, col, seed[1:])
        grid[0, col] = seed[0]
        for up, ch in enumerate(climb):
            _put(grid, top + up, col, ch)
        col += len(seed)
    # A byte is two cells, and a level 256.
    size = f"{128 * (len(moves) + 1):X}"
    _stamp(grid, 0, col, f" {size}", "\\" * len(size))
    return grid, inputs


def _levels_layouts(truth_table: str, least: int) -> Iterator[TemplateLayout]:
    """Yield the layouts of the walks by level, unless none can be under ``least``."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    # An input's eight rows, less the slants' trailing blanks.
    if not essential or 30 * len(essential) >= least:
        return
    for order in named_orders(essential):
        if drawn := _levels_grid(n, order, read_at(truth_table, order, n)):
            yield _drawn(*drawn)


def _layout(truth_table: str) -> TemplateLayout:
    """Return the shortest of the table's, its complement's and its machines' layouts.

    The complement wins on tables of mostly ones ([ablations.complement_writers]),
    a machine on tables few states answer ([ablations.state_machine]).
    """
    layouts = [_drawn(*_grid(truth_table, invert=invert)) for invert in (False, True)]
    least = min(len(layout.source) for layout in layouts)
    layouts += _machine_layouts(truth_table, least)
    layouts += _chained_layouts(truth_table)
    least = min(len(layout.source) for layout in layouts)
    layouts += _levels_layouts(truth_table, least)
    return min(layouts, key=lambda layout: len(layout.source))


def _drawn(grid: _Grid, inputs: list[int]) -> TemplateLayout:
    height = max(r for r, _ in grid) + 1
    width = max(c for _, c in grid) + 1
    slots = set(inputs)
    parts: list[str | InputSlot] = []
    for r in range(height - 1, 0, -1):
        line = "".join(grid.get((r, c), " ") for c in range(width)).rstrip()
        parts.append(line + "\n")
    ground = "".join(grid.get((0, c), " ") for c in range(width)).rstrip()
    start = 0
    for c in sorted(slots):
        parts.append(ground[start:c])
        parts.append(_INPUT)
        start = c + 1
    parts.append(ground[start:])
    return layout_fragments(tuple(part for part in parts if part != ""))


def vines(truth_table: str) -> str:
    """Return the program with every input 0 (the template's zero fill)."""
    return _layout(truth_table).source.replace("$", PAIR[0])


def vines_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def vines_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The default layout: every row's columns are fixed by the vines."""
    return request.template_source()
