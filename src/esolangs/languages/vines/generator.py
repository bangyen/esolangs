r"""Vines Boolean program generator: a memory table and a hex-addressed read.

Writer vines climb the table: ``b`` or ``d`` steps to the next cell and ``@``
writes the vine's value.  A pair of columns goes up from the first cell and down
from the last.  From about five inputs on more pairs stand over the reader, whose
rows are mostly blank: one vine slants over it and branches up into each.  A
pair's vine spells its cell on the way up, ``b`` a unit and ``^`` a hex digit, a
vine of the flipped value beside it feeding every ``^``, and parts into one column
up and one down; the pairs share the table so that all end about level.  Memory
stems size the plane.

A feeder beside a pair branches into each ``^`` it feeds: the seed is duplicated
(page line 134) and the copy at the ``^`` vanishes (line 283); no vine goes on
through a ``^`` unbranched.  So a pair's ``\`` down, which stands in the next
pair's feeder column, keeps a row clear of that feeder's last ``^``.

Or the writers stand in pairs on the ground beside the reader (:mod:`.ground`),
each addressed by a feeder digit sown at once, which an ``o`` may flip between
nudges; four spellings are raced, flips and ``b``/``d`` units each on or off.
Against the shipped layouts with the clearance, area 0.692 on 48 random tables
at n=8 (all shorter), 0.965 on 12 at n=10, none shorter from n=11; 0.788 over the
12 tables at n=8, 10 and 12, 25 of 36 shorter; none longer anywhere at n=5..14.

A cell holds a row, ``F`` or nothing, or three cells hold four rows
(:func:`_thirds`): a cell can hold a value, its flip by ``o`` or nothing, and a
read of two of them looks the answer up in 32 cells more.

Each input is a seed, ``0`` or ``F``; four rows of ``<`` and ``>`` leaves turn
it into its bit of the address, and the bits of one hex digit fold into one
vine by merges (NOR) and ``o``.  Each digit is written to a cell, and the reader
climbs until they all are; then one vine of it reads them in turn and feeds them
to the ``^`` of another, which blooms the table's cell with ``*`` and writes the
answer to the last cell (``q d @``), a read ``F`` shifted to 1 on the way
(:func:`_ones`).  A ``0`` vine left of the reader writes 0
over every digit once the last is read, so only the answer differs between rows.
The first generation may read the table before it is all written; the third
changes nothing, so the run halts.

Size:
    lookup: O(k) pairs of columns, O(T/k) rows, over an O(k)-square reader:
    1.28T + O(T/k) cells for a random table; n=4 parity: 220 chars.

Decisions:
    Only the answer differs between rows (2026-12-29): the digit cells once
    kept a row's address, which the next generation read.  Now the reader
    waits until the digits are stored and a ``0`` vine left of it writes 0
    over them after the last read (:func:`_cleared`).  Tried: clearing after
    the reader's top, area 1.170 / 1.015 / 1.022 / 1.002 of main on random
    tables at n=8 / 10 / 12 / 14 and 1.288 / 1.095 / 1.022 over the 12 tables
    at n=8 / 10 / 12; after a cell-a-row reader's last digit read (shipped),
    1.116 / 1.009 / 1.022 / 1.002 and 1.222 / 1.037 / 1.022; after the last
    column's last read for the thirds reader too, wrong at n=11, whose other
    vines read digits later.  The reader's own vines hold row values, so
    none can write the 0.

    The answers are 0 and 1 (2026-12-29, the pair nearest 0/1): three ``>``
    leaves beside the reader's ``*qd`` shift a read ``F`` to 1, and a
    constant 1 is one ``1`` vine writing the last cell.  The writers keep
    ``F``: a pair's feeder is the flipped value and must add the digit 0 at
    every ``^``.  Area against ``0``/``F``: 1.000 on random tables at n=8 to
    14 and the 12 tables at n=8 to 12; chars 1.000 to 1.004.
"""

from __future__ import annotations

import itertools
from bisect import bisect_left, bisect_right
from collections.abc import Sequence

from esolangs.generation.grid import grid_area, grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.vines.descriptor import PAIR
from esolangs.languages.vines.ground import _climb, _Grid, ground

_INPUT = InputSlot(1, PAIR)
#: Weights of a hex digit's inputs, in input order: neighbours then never need
#: the leaf column between them on the same row.
_ORDER = (2, 3, 0, 1)

#: Whether a cell holds a row, or three cells four, all raced.
_THIRDS = (False, True)
#: Whether writers also stand over the reader, both raced.
_OVER = (False, True)
#: Whether a pair has its column down, 1 or 0.
_DOWN = 1
#: The first column past the ground's pair, and one clear: a vine from there
#: would enter an ``@`` beside it.
_CLEAR = 4
#: Whether the writers may stand in pairs on the ground instead, each addressed
#: by a sown feeder digit (:mod:`.ground`).
_GROUND = True
#: Whether a ground pair's feeder may flip by ``o``, and whether its climb may
#: take ``b`` and ``d`` units: each raced on and off.
_FLIPS = (True, False)
_UNITS = (True, False)


def _put(grid: _Grid, row: int, col: int, ch: str) -> None:
    assert (row, col) not in grid
    grid[row, col] = ch


def _spelled(cell: int, feed: int, size: int) -> str:
    """Return the climb of a vine to ``cell``, ``^`` appending the digit ``feed``.

    ``b`` and ``d`` step a unit up and down.  The pointer stays below ``size``:
    the page wraps it only on a step.
    """
    if cell < max(feed, 1):
        return "b" * cell
    # The units past the digit, eight at most either way; the climb's highest
    # cell, ``cell - units``, stays below ``cell``'s 16-step or ``size``.
    units = (cell - feed + 8) % 16 - 8
    high = (cell - feed - units) // 16
    assert high >= 0
    assert cell - units < size
    climb = f"{_spelled(high, feed, size)}^{'b' * units or 'd' * -units}"
    return min("b" * cell, climb, key=len) if cell < 16 else climb


type _Span = tuple[int, int, int, int]
#: The cells chosen for each four rows, last first.
type _Path = tuple[tuple[int, int, int], _Path] | None


def _pack(cells: Sequence[int], starts: Sequence[int], feed: int) -> list[_Span]:
    """Share the cells out to pairs whose climbs start at rows ``starts``.

    A pair's span ``low, cell, cell, high`` climbs down from its cell and up.
    Each fills the least height that holds the cells; the first pair goes up
    from the first cell and down from the last, past all of :data:`_LOOKUP`.
    """
    size = len(cells)
    # The rows a climb to each cell takes: a step, a write and a flip.
    rows, sign = [0], 1
    for cell in cells:
        rows.append(rows[-1] + 1 + (1 + (cell != sign) if cell else 0))
        sign = cell or sign
    # A pair starts unflipped, which may cost it one flip more.
    spare = feed > 0
    last = size - len(_LOOKUP) * spare

    def reached(cell: int, room: int) -> int:
        return bisect_right(rows, rows[cell] + max(0, room - spare)) - 1

    def fill(height: int) -> list[_Span]:
        room = height - starts[0]
        low = min(last, reached(0, room))
        high = bisect_left(rows, rows[-1] + spare - room)
        high = max(low, min(last, high)) if _DOWN else last
        spans = [(high, size, 0, low)]
        for start in starts[1:]:
            if low < high:
                room = height - start
                # A cell that ends in the fed digit is spelled without units.
                cell = min(reached(low, room * _DOWN), high - 1)
                cell = max(feed, (cell - feed) // 16 * 16 + feed)
                up = min(high, reached(cell, room))
                spans.append((min(low, cell), cell, cell, up))
                low = max(low, up)
        return spans if low >= high else []

    least = starts[0] + rows[-1] - rows[last]
    heights = range(starts[0] + 3 * size + 3)
    return fill(bisect_left(heights, 1, least, key=lambda at: bool(fill(at))))


def _over(grid: _Grid) -> list[tuple[int, int]]:
    """Return the rows and columns of the pairs over the reader, lowest first.

    One vine slants left over the reader, all that ``grid`` holds yet, and
    branches up every other column.
    """
    right = max(col for _, col in grid) + 2
    right += (right - _CLEAR) % 2
    # Its stem stays ``|``: a ``\`` left above its seed would make it a digit of
    # the memory size.  Ignored seeds at the right end alone can leave rise 1.
    rise = max(max(row + col for row, col in grid) + 2 - right, 2)
    return [(rise + right - col, col) for col in range(right, _CLEAR, -2)]


def _writers(
    grid: _Grid, cells: Sequence[int], value: str, over: Sequence[tuple[int, int]]
) -> None:
    """Grow a pair of writer columns left of the reader, and pairs at ``over``.

    A pair is two columns wide at any size.  Its vine climbs to its first cell
    beside one of the flipped value that feeds every ``^``, then branches where
    all do.
    """
    feed = int(value, 16) ^ 15
    # The longest climb, and clear of the next pair's; each spelled once, so the
    # band clears the very climb drawn.
    climbs = {
        cell: _spelled(cell, feed, len(cells)) for cell in range(feed, len(cells), 16)
    }
    branch = max(map(len, climbs.values())) + 2
    begin = branch + 2
    starts = [1, *(row + 2 + begin for row, _ in over)]
    (high, _, _, low), *spans = _pack(cells, starts, feed)
    # A pair's ``\`` stands in the next pair's feeder column, on the row of a
    # longest climb's last ``^``: the feeder would grow into both, going on past
    # the ``^`` unbranched.  Then all branch a row higher, clear of every ``^``.
    if any(
        _climb(cells[low:cell][::-1], "d") and climbs[nxt].rfind("^") + 3 == branch
        for (low, _, cell, _), (_, nxt, _, _) in itertools.pairwise(spans)
    ):
        branch += 1
        begin += 1
        starts = [1, *(row + 2 + begin for row, _ in over)]
        (high, _, _, low), *spans = _pack(cells, starts, feed)
    # The ground's pair starts at cell 0; the right one goes down from the last.
    up, down = _climb(cells[:low], "b"), _climb(cells[high:][::-1], "d")
    _stamp(grid, 0, 0, value, *up.removeprefix("b"))
    if down:
        _stamp(grid, 0, 1, "F", *down)
    drop = len(_climb(cells[-len(_LOOKUP) :][::-1], "d"))
    if value != "F" and drop < len(down):
        # Past the look-up's answers, F drops to the table's 7.
        _put(grid, 1 + drop, 2, ">")
    if not spans:
        return
    _stamp(grid, 0, over[0][1], value, *"|" * (over[0][0] - 1))
    for at, ((row, col), span) in enumerate(zip(over, spans, strict=False), 1):
        low, _, cell, high = span
        # Up, and left to the next; the branch parts into a pair's two vines.
        _stamp(grid, row, col - 1, "\\|" if at < len(spans) else " |", "\\|")
        if at < len(spans):
            _put(grid, row + 1, col - 2, "\\")
        climb = climbs[cell]
        _stamp(grid, row + 2, col - 1, "|", *climb.ljust(branch + 1, "|"))
        nudges = climb.rfind("^") + 1
        assert nudges, "a pair's climb sows its feeder digit"
        _stamp(grid, row + 2, col, "o", *"|" * (nudges - 1))
        up, down = _climb(cells[cell:high], "b"), _climb(cells[low:cell][::-1], "d")
        _stamp(grid, row + 2 + begin, col - 1, *up.removeprefix("b"))
        if down:
            # Buds take only a straight vine.
            _stamp(grid, row + 2 + branch, col - 2, "\\", "|", *down)


def _weights(k: int) -> list[list[int]]:
    """Return the essential inputs' address weights by hex digit, high first."""
    return [
        [low + p for p in _ORDER if low + p < k] for low in reversed(range(0, k, 4))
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


def _kept(left: int) -> str:
    """Return the climb to the digit with ``left`` more after it.

    The last one, whose rows push the writers up, is in cell 0, and the others
    are below the answer's.
    """
    return "d" * (left + (left > 0))


def _appended(digits: int, base: str = "") -> tuple[str, str]:
    """Return a pointer's climb past ``digits`` nudges, and the vine feeding them.

    The feeder has read the first digit and steps to the next, the last one two
    cells up; ``base`` is added to the pointer after the first.
    """
    pointer = feeder = ""
    for left in range(digits - 1, 0, -1):
        pointer += "^" + base
        feeder += "b" * (1 + (left == 1)) + "*"
        rows = max(len(pointer), len(feeder))
        pointer, feeder, base = pointer.ljust(rows, "|"), feeder.ljust(rows, "|"), ""
    return f"{pointer}^{base}", feeder


def _read(grid: _Grid, digits: int, reader: int, wait: int = 0) -> int:
    """Grow a reader of a cell a row, ``wait`` rows up; return its last column.

    The right vine reads the digits this generation stored, and the left one
    appends each to its pointer.
    """
    pointer, feeder = _appended(digits)
    start = _kept(digits - 1) + "*"
    climbs = "|" * len(start) + pointer + "b*qd@", start + feeder
    _ones(grid, reader, len(climbs[0]) + wait)
    return _climbs(grid, reader, *("|" * wait + climb for climb in climbs))


def _read_thirds(
    grid: _Grid, digits: int, first: int, reader: int, wait: int = 0
) -> int:
    """Grow a reader of three cells for four rows; return its last column.

    The second vine reads the half's cell and the fourth the shared one, whose
    address has the lowest bit of the top digit shifted out; ``first`` shared
    top digits come before the halves'.  The two merge, and the first vine reads
    the answer at the first input and their digit.
    """
    start = (_kept(digits - 2) + "*").ljust(digits + 1, "|")
    pointer, feeder = _appended(digits - 1, "b" * first)
    half = f"{_kept(digits - 1)}*q{pointer}b*"
    fed = f"{start}|{feeder}"
    pointer, feeder = _appended(digits - 1)
    shared = "|" * (digits + 1) + pointer + "b*|"
    top = max(len(half), len(shared))
    _put(grid, wait + digits + 1, reader + 5, ">")
    _put(grid, wait + len(shared), reader + 4, ">")
    climbs = (
        ("|" * (digits + 1) + "^ddd").ljust(top + 2, "|") + "^*qd@",
        half.ljust(top, "|") + "/\\",
        fed.ljust(top) + "\\",
        shared.ljust(top, "|"),
        f"{start}{feeder}",
    )
    _ones(grid, reader, len(climbs[0]) + wait)
    return _climbs(grid, reader, *("|" * wait + climb for climb in climbs))


def _ones(grid: _Grid, reader: int, rows: int) -> None:
    """Shift the answer ``F`` read at ``*`` down to 1 by the time ``@`` writes it.

    The pointer's climb ends ``*qd@`` on row ``rows``: a ``>`` right of each of
    the three before ``@`` shifts the vine's value right once after it acts,
    ``F`` to ``7``, ``3`` and ``1``, and leaves 0 as it is.
    """
    for row in range(rows - 3, rows):
        _put(grid, row, reader + 1, ">")


def _cleared(digits: int, wait: int) -> str:
    """Return the climb writing 0 over the ``digits`` cells from row ``wait`` on.

    A ``0`` seed's vine holds 0; the digits are in cell 0 and below the answer's.
    """
    return "|" * wait + "@" + "dd@" * (digits > 1) + "d@" * (digits - 2)


def _climbs(grid: _Grid, col: int, *climbs: str) -> int:
    """Draw climbs from ``0`` seeds in the columns from ``col``; return the last."""
    for at, climb in enumerate(climbs, col):
        _stamp(grid, 0, at, "0", *climb)
    return col + len(climbs) - 1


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


#: What a cell holds, by how its writer writes it: 1, flipped or not at all.
_CELL = {0: 0, 1: 7, -1: 8}


def _merged(half: int, shared: int) -> int:
    """Return the digit a half's cell and a shared one merge to."""
    return 15 ^ (_CELL[half] | _CELL[shared] >> 1)


#: The two rows, the first input 0 and 1, that a merged digit stands for.  Under
#: any shared cell the half's three make three of the four pairs, and each shared
#: cell leaves out another: no two halves are both left out by all three.
_ROWS = {15: 0, 3: 0, 11: 1, 4: 1, 12: 2, 7: 2, 8: 3}
#: The answers at the end of the memory: sixteen cells a value of the first
#: input, then the digits and the answer.
_LOOKUP = [
    *(_ROWS.get(digit, 0) >> first & 1 for first in (0, 1) for digit in range(16)),
    *[0] * 16,
]


def _thirds(table: str) -> list[int]:
    """Return the cells for four rows in three, the shared quarter first.

    A row of the first input's halves is a pair of rows, and a shared cell
    serves two of them, the lowest bit of their top digit apart.  Of the cells
    that stand for them the ones of the fewest rows are taken.
    """
    pairs = [
        int(a) + 2 * int(b)
        for a, b in zip(table, table[len(table) // 2 :], strict=False)
    ]
    choices: dict[tuple[int, int], list[tuple[int, int, int]]] = {}
    for shared, zero, one in itertools.product(_CELL, repeat=3):
        rows = _ROWS[_merged(zero, shared)], _ROWS[_merged(one, shared)]
        choices.setdefault(rows, []).append((shared, zero, one))
    apart = 16 ** ((len(table).bit_length() - 3) // 4)
    firsts = [at for at in range(len(pairs)) if not at & apart]
    # The least rows, and the choices, by the last sign written in each third.
    paths: dict[tuple[int, ...], tuple[int, _Path]] = {(1, 1, 1): (0, None)}
    for at in firsts:
        after: dict[tuple[int, ...], tuple[int, _Path]] = {}
        for signs, (least, path) in paths.items():
            for cells in choices[pairs[at], pairs[at + apart]]:
                written = [pair for pair in zip(cells, signs, strict=True) if pair[0]]
                climb = least + sum(1 + (cell != sign) for cell, sign in written)
                ends = tuple(
                    cell or sign for cell, sign in zip(cells, signs, strict=True)
                )
                if ends not in after or climb < after[ends][0]:
                    after[ends] = climb, (cells, path)
        paths = after
    _, path = min(paths.values(), key=lambda found: found[0])
    out = [0] * (3 * len(firsts))
    for rank, at in reversed([*enumerate(firsts)]):
        assert path is not None
        (shared, zero, one), path = path
        out[rank] = shared
        out[len(firsts) + at], out[len(firsts) + at + apart] = zero, one
    return out


def _grid(
    truth_table: str,
    *,
    thirds: bool,
    over: bool,
    spelling: tuple[bool, bool] | None = None,
    cap: int | None = None,
) -> tuple[_Grid, list[int]] | None:
    """Return the characters by (row above the ground, column) and input columns.

    ``thirds`` keeps four rows in three cells, None below two essential inputs;
    ``over`` stands a part of the writers over the reader; ``spelling``, flips
    and units, stands them in ground pairs instead, None if they cannot take
    less area than ``cap``.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    k = len(essential)
    if thirds and k < 2:
        return None
    # Each digit's address weights; the first input picks the answer's row.
    digits = [[k - 1], *_weights(k - 1)] if thirds else _weights(k)
    ranked = sorted(
        zip(itertools.chain(*digits), essential, strict=False), reverse=True
    )
    table = read_at(truth_table, [i for _, i in ranked], n)
    if thirds:
        cells = [0, *_thirds(table), 0, *_LOOKUP]
    else:
        cells = [0, *map(int, table), *[0] * len(digits)]
        cells += [0] * (len(cells) % 2)
    grid: _Grid = {}
    col = _CLEAR
    for digit in format(len(cells) // 2, "X"):
        _put(grid, 0, col, digit)
        _put(grid, 1, col - 1, "\\")
        col += 2
    # A vine left of the reader clears the digits once it has read them all.
    clear = col - 1

    def read(target: _Grid, wait: int) -> int:
        if thirds:
            first = 1 << (k - 2) % 4
            return _read_thirds(target, len(digits), first, clear + 1, wait)
        return _read(target, len(digits), clear + 1, wait)

    if not digits:
        # A constant's one vine writes its 1 to the last cell, the answer.
        if table == "1":
            _stamp(grid, 0, 1, "1", "d", "@")
        inputs, _ = _sow(grid, [None] * n, 0, col - 2)
        return grid, inputs
    probe: _Grid = {}
    reader = read(probe, 0)
    bits = [
        (d, 0 if thirds and not d else w % 4) for d, ws in enumerate(digits) for w in ws
    ]
    place = dict(zip(essential, bits, strict=True))
    inputs, columns = _sow(grid, [place.get(i) for i in range(n)], k, reader)
    # The reader waits until every digit is stored, so a generation reads its
    # own digits and the clear leaves them 0 at its end.
    written = 0
    for left, xs in enumerate(reversed(columns)):
        x, row = _fold(grid, xs, _shifted(k) + 1)
        _stamp(grid, row, x, *_kept(left), "@")
        written = max(written, row + len(_kept(left)))
    if digits:
        first_read = min(row for (row, _), ch in probe.items() if ch == "*")
        read(grid, max(0, written + 1 - first_read))
        # A cell a row's last column reads the digits, the last at its last ``*``;
        # the thirds' other vines read some too, so theirs waits for the top.
        last = max(
            row
            for (row, col), ch in grid.items()
            if clear < col <= reader and (thirds or (col == reader and ch == "*"))
        )
        _stamp(grid, 0, clear, "0", *_cleared(len(digits), last))
    if spelling is not None:
        assert not thirds
        assert not over
        return ground(grid, inputs, cells, spelling, cap)
    _writers(grid, cells, "7" if thirds else "F", _over(grid) if over else [])
    return grid, inputs


def _stamp(grid: _Grid, row: int, col: int, *lines: str) -> None:
    """Draw ``lines`` upward from ``row``, spaces left clear."""
    for up, line in enumerate(lines):
        for right, ch in enumerate(line):
            if ch != " ":
                _put(grid, row + up, col + right, ch)


def _layout(truth_table: str) -> TemplateLayout:
    """Return the table's layout of the least area."""
    drawn = [
        _drawn(*each)
        for thirds, over in itertools.product(_THIRDS, _OVER)
        if (each := _grid(truth_table, thirds=thirds, over=over))
    ]
    if _GROUND:
        # Ground pairs are drawn only where they can take less area.
        cap = min(grid_area(each.source) for each in drawn)
        drawn += [
            _drawn(*each)
            for spelling in itertools.product(_FLIPS, _UNITS)
            if (
                each := _grid(
                    truth_table, thirds=False, over=False, spelling=spelling, cap=cap
                )
            )
        ]
    return min(drawn, key=lambda each: grid_rank(each.source))


def _drawn(grid: _Grid, inputs: list[int]) -> TemplateLayout:
    height = max(r for r, _ in grid) + 1
    width = max(c for _, c in grid) + 1
    *above, ground = (
        "".join(grid.get((r, c), " ") for c in range(width)).rstrip()
        for r in reversed(range(height))
    )
    parts: list[str | InputSlot] = [f"{line}\n" for line in above]
    start = 0
    for c in sorted(inputs):
        parts += [ground[start:c], _INPUT]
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
