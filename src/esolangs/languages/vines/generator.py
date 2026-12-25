"""Vines Boolean program generator: a memory table and a hex-addressed read.

Writer vines, value ``F``, climb the table: ``b`` or ``d`` steps to the next
cell and ``@`` writes ``F`` where the row's bit is 1.  A pair of columns goes
up from the first cell and down from the last.  From about eight inputs on more
pairs stand over the reader, whose rows are mostly blank: one vine slants over
it and branches up into each.  A pair's vine spells its cell on the way up,
``b`` a unit and ``^`` a hex digit, a ``0`` vine beside it feeding every ``^``,
and parts into one column up and one down; the pairs share the table so that
all end about level.  Memory stems size the plane at T + 2 cells.
Each input is a seed, ``0`` or ``F``; four rows of ``<`` and ``>`` leaves turn
it into its bit of the address, and the bits of one hex digit fold into one
vine by merges (NOR) and ``o``.  The digit vines run diagonally to the reader
column, high digit first, where ``^`` appends each to the reader's pointer;
the reader then blooms its cell with ``*`` and writes it to the last cell
(``q d @``).  Where the climb outlasts the read, the second generation reads
the whole table and the third changes nothing: the run halts with the answer
in the last cell.

A table that a machine of at most 15 states answers, reading the inputs in
order (:mod:`esolangs.generation.machine`), also races a walk.  The inputs and
the machine's moves are written to cells of their own; one vine carries the
state, a hex digit, and at each input reads its next state from the cell that
the two address, seven rows of three characters an input.

Size:
    lookup: O(k) pairs of columns, O(T/k) rows, over an O(k)-square reader:
    1.5T + O(T/k) cells for a random table; n=4 parity: 201 chars.
    walk: seven rows an input, three columns a move; n=12 parity: 534 chars.
"""

from __future__ import annotations

import itertools
from bisect import bisect_left, bisect_right
from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Weights of a hex digit's inputs, in input order: neighbours then never need
#: the leaf column between them on the same row.
_ORDER = (2, 3, 0, 1)

#: Whether writers also stand over the reader, both raced.
_OVER = (False, True)
#: Whether a pair has its column down, 1 or 0.
_DOWN = 1
#: The first column past the ground's pair, and one clear: a vine from there
#: would enter an ``@`` beside it.
_CLEAR = 4

type _Grid = dict[tuple[int, int], str]


def _put(grid: _Grid, row: int, col: int, ch: str) -> None:
    assert (row, col) not in grid
    grid[row, col] = ch


def _climb(grid: _Grid, row: int, col: int, bits: str, step: str, lead: int) -> None:
    """Write F at each 1 of ``bits``, ``lead`` steps before the first."""
    climb = "".join(step + "@" * (bit == "1") for bit in bits).rstrip(step)
    _stamp(grid, row, col, *(step * lead + climb.removeprefix(step) if climb else ""))


def _spelled(cell: int) -> str:
    """Return the climb of a vine to ``cell``: ``b`` a unit, ``^`` a hex digit."""
    return "^".join("b" * int(digit, 16) for digit in f"{cell:X}")


type _Span = tuple[int, int, int, int]


def _pack(table: str, starts: Sequence[int]) -> list[_Span]:
    """Share the table out to pairs whose climbs start at rows ``starts``.

    A pair's span ``low, cell, cell, high`` climbs down from its cell and up.
    Each fills the least height that holds the table; the first pair goes up
    from the first cell and down from the last.
    """
    size = len(table)
    # The rows a climb to each cell takes: a step, and a write at a 1.
    rows = [0, *itertools.accumulate(1 + (bit == "1") for bit in table)]

    def reached(cell: int, room: int) -> int:
        return bisect_right(rows, rows[cell] + max(0, room)) - 1

    def fill(height: int) -> list[_Span]:
        room = height - starts[0]
        low = reached(0, room)
        # The spare cell and the answer's are the last two.
        high = max(low, bisect_left(rows, rows[-1] + 2 - room)) if _DOWN else size
        high = min(high, size)
        spans = [(high, size, 0, low)]
        for start in starts[1:]:
            if low < high:
                room = height - start
                # A cell that ends in a 0 digit is spelled without its units.
                cell = min(reached(low, room * _DOWN), high - 1) // 16 * 16
                up = min(high, reached(cell, room))
                spans.append((min(low, cell), cell, cell, up))
                low = max(low, up)
        return spans if low >= high else []

    heights = range(starts[0] + 2 * size + 3)
    return fill(bisect_left(heights, 1, key=lambda height: bool(fill(height))))


def _over(grid: _Grid) -> list[tuple[int, int]]:
    """Return the rows and columns of the pairs over the reader, lowest first.

    One vine slants left over the reader, all that ``grid`` holds yet, and
    branches up every other column.
    """
    right = max(col for _, col in grid) + 2
    right += (right - _CLEAR) % 2
    rise = max(row + col for row, col in grid) + 2 - right
    return [(rise + right - col, col) for col in range(right, _CLEAR, -2)]


def _writers(grid: _Grid, table: str, over: Sequence[tuple[int, int]]) -> None:
    """Grow a pair of writer columns left of the reader, and pairs at ``over``.

    A pair is two columns wide at any size.  Its vine climbs to its first cell
    beside a ``0`` vine that feeds every ``^``, then branches where all do.
    """
    # The longest climb, and clear of the next pair's.
    branch = max(len(_spelled(cell)) for cell in range(0, len(table), 16)) + 2
    begin = branch + 2 if over else 1
    pairs = [(0, _DOWN), *((row + 2, col - 1) for row, col in over)]
    spans = _pack(table, [row + begin for row, _ in pairs])
    if over:
        _stamp(grid, 0, over[0][1], "F", *"|" * (over[0][0] - 1))
    taken = over[: len(spans) - 1]
    for at, (row, col) in enumerate(taken, 1):
        # Up, and left to the next; the branch parts into a pair's two vines.
        _stamp(grid, row, col - 1, "\\|" if at < len(taken) else " |", "\\|")
        if at < len(taken):
            _put(grid, row + 1, col - 2, "\\")
    for (row, col), (low, down, cell, high) in zip(pairs, spans, strict=False):
        _put(grid, row, col, "|" if row else "F")
        if over:
            climb = _spelled(cell)
            _stamp(grid, row + 1, col, *climb.ljust(branch + 1, "|"))
            if nudges := climb.rfind("^") + 1:
                feed = "o" if row else "0"
                _stamp(grid, row, col + 1, feed, *"|" * (nudges - 1))
            if low < down:
                _put(grid, row + branch, col - 1, "\\")
                # Buds take only a straight vine.
                _put(grid, row + branch + 1, col - 1, "|")
        elif _DOWN:
            _put(grid, 0, col - 1, "F")
        _climb(grid, row + begin, col, table[cell:high], "b", 0)
        _climb(grid, row + begin, col - 1, table[low:down][::-1], "d", 1 if cell else 3)


def _weights(k: int) -> list[list[int]]:
    """Return the essential inputs' address weights by hex digit, high first."""
    return [
        [low + p for p in _ORDER if low + p < k]
        for low in range((k - 1) // 4 * 4, -1, -4)
    ]


def _sow(
    grid: _Grid, places: list[tuple[int, int] | None], k: int, reader: int
) -> tuple[list[int], list[list[int]]]:
    """Sow the inputs right of ``reader``; return their columns and bit vines.

    Each place is the input's digit and bit in it, None for an ignored one,
    whose seed, under a leaf or nothing, stops at once.
    """
    inputs: list[int] = []
    columns: list[list[int]] = []
    # The next column free of seeds, and the next clear of the last bit's leaves.
    free, x = reader + 1, reader + 2
    for place in places:
        if place is None:
            inputs.append(free)
            _put(grid, 0, free, "0")
            free += 1
            continue
        digit, position = place
        if digit == len(columns):
            x += digit > 0
            columns.append([])
        x = max(x, free)
        inputs.append(x)
        columns[-1].append(x)
        _put(grid, 0, x, "0")
        side, leaf = (1, ">") if position < 2 else (-1, "<")
        for row in range(1, 1 + _shifted(k)):
            _put(grid, row, x, "|")
            if row < 4:
                _put(grid, row, x + side, leaf)
        if position in (1, 2):
            _put(grid, 4, x - side, "<" if position == 1 else ">")
        free, x = x + 1, x + 2
    return inputs, columns


def _places(k: int) -> list[tuple[int, int]]:
    """Return each column's digit and bit in it, in :func:`_weights` order."""
    return [(d, w % 4) for d, ws in enumerate(_weights(k)) for w in ws]


def _read(grid: _Grid, digits: list[tuple[int, int]], reader: int) -> int:
    """Run the digit vines into the reader column; return the row above."""
    top = 1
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


def _grid(truth_table: str, *, over: bool) -> tuple[_Grid, list[int]]:
    """Return the characters by (row above the ground, column) and input columns.

    ``over`` stands a part of the writers over the reader.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    k = len(essential)
    # Address bit w reads the essential input of weight w.
    weights = [w for digit in _weights(k) for w in digit]
    ranked = sorted(zip(weights, essential, strict=True), reverse=True)
    table = read_at(truth_table, [i for _, i in ranked], n)
    grid: _Grid = {}
    col = _CLEAR
    for digit in format(len(table) // 2 + 1, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    reader = col - 1
    _put(grid, 0, reader, "0")
    place = dict(zip(essential, _places(k), strict=True))
    inputs, columns = _sow(grid, [place.get(i) for i in range(n)], k, reader)
    digits = [_fold(grid, xs, _shifted(k) + 1) for xs in columns]
    top = _read(grid, digits, reader)
    for row, ch in enumerate("*qd@", top):
        _put(grid, row, reader, ch)
    _writers(grid, table, _over(grid) if over else [])
    return grid, inputs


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
#: The digit an answer sits at in its state's row.
_ANSWER = 14


def _machine_grid(n: int, order: list[int], found: Machine) -> tuple[_Grid, list[int]]:
    """Draw a walk of the inputs ``order`` by ``found``, and the input columns.

    Row ``s`` of sixteen cells is state ``s``'s: its moves on 0 and F at those
    digits, its answer at E and stored inputs at 1 to 13.  One generation
    fills the plane, the next walks it.
    """
    grid: _Grid = {}
    _stamp(grid, 0, 1, f"{found.start:X}0", "|b", "|*")
    row = 3
    for i in range(1, len(order) + 1):
        step = _STEP if (i + 1) % 13 else _SKIP
        _stamp(grid, row, 0, *step)
        row += len(step)
    # The last cell walked holds E, so the last read is the answer's.
    _stamp(grid, row, 0, "\\||", "^\\", "^", *"*qd@")
    # The cells walked, as a state's row and a digit.
    place = {i: divmod(at, 13) for at, i in enumerate([*order, n])}
    col = 3
    inputs: list[int] = []
    for i in range(n + 1):
        inputs.append(col)
        if i in place:
            high, low = place[i]
            seed = "0" if i < n else f"{_ANSWER:X}"
            col = _store(grid, col, seed, high, low + 1)
        else:
            _put(grid, 0, col, "0")
            col += 1
    constant = inputs.pop()
    assert grid[0, constant] == f"{_ANSWER:X}"
    for digit, moves in zip((0, 15), found.moves, strict=True):
        for state, to in enumerate(moves):
            if to:
                col = _store(grid, col, f"{to:X}", state, digit)
    for state, answer in enumerate(found.answers):
        if answer:
            col = _store(grid, col, "F", state, _ANSWER)
    _stamp(grid, 0, col, " 80", "\\\\")
    return grid, inputs


def _store(grid: _Grid, col: int, value: str, high: int, low: int) -> int:
    """Write ``value`` to cell ``16 * high + low``; return the next free column."""
    if high:
        _stamp(grid, 0, col, f"{value}{high:X}{low:X}", "^ |", "|\\", "^", "@")
        return col + 3
    _stamp(grid, 0, col, f"{value}{low:X}", "^", "@")
    return col + 2


#: A state is a hex digit, and one digit is no state.
_STATES = 15


def _walk(truth_table: str) -> TemplateLayout | None:
    """Return the layout of the walk by a machine, if few states answer the table."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    found = machine(read_at(truth_table, essential, n), _STATES) if essential else None
    return found and _drawn(*_machine_grid(n, essential, found))


def _layout(truth_table: str) -> TemplateLayout:
    """Return the table's layout or its walk's, whichever has the least area."""
    lookups = [_drawn(*_grid(truth_table, over=over)) for over in _OVER]
    return min(
        filter(None, (*lookups, _walk(truth_table))),
        key=lambda drawn: grid_rank(drawn.source),
    )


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
