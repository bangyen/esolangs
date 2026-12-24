"""``_@/"`` Boolean program generator: the data pointer walks to a table cell.

The instruction pointer runs once along the tile's first row.  A read test
``,|`` at an even column x of row 2 faces down-right at a ``0``, so a 0 turns
the data pointer down and a 1 leaves it diagonal: after k ``^`` it stands at x
or x + k.  With 4 | k that is row 2 again, where a second ``|`` turns only the
diagonal pointer and seven ``~`` restore the heading.  The last test moves 3
to the table in row 1.  The first starts in row 0, so it moves 2.  For 0110:

    ~,|^^|~~~~~~~,|^^^._
    0011 0
    0 0
     0 0

From six inputs or so the last three pick one of eight cells instead, so two
rows hold the table in half the columns (:func:`_blocks`).

Inputs the table cannot tell apart share a weight: a 1 moves 4 a unit of
it, over the answers by a count a class, each held twice; a symmetric table
holds m + 1.  The even inputs' count above the odd ones' at n=10 is 660
chars against the generic walk's 2,283, a table no named witness reaches.  An
ignored input is read into a cell the next read overwrites, or after the
last test.  A constant half of the first essential input is steered to an odd
column, where no read test fires, so every walk from it ends on one cell.
Where the leading inputs leave only two tables, one walk finds which and a
second takes that bit for its first input, and a third the second's
(:func:`_split`; three random 5-input tables xored: 29,102 -> 3,109 chars).
A table a small state machine answers is walked by one block a state
(:func:`~esolangs.languages.at_slash_quote.walk.walked`; two adjacent ones at
n=12: 8,479 -> 455 chars), in each order the reads may leave the inputs in (two
6-bit numbers sharing a bit: 8,844 -> 888 cells).

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, 4(T/2+14n-5) from n=6, or
    4(T/2+10n+5) with a constant half from n=5; O(n) symmetric: 56n-16 cells
    from n=5; n=4 parity: 104 chars, n=10 random 1847: 2,283 chars.  A split is
    four rows about ``4 * (2^m + 2^(n-m+1))`` wide: 2,851 chars against 8,479 for
    a 6+6 xor.  Its circles are a lap a stride, linear in commands.

Decisions:
    A table has no subtrees to share.  The walk reads no cell of another tile
    that an earlier read changed, so it does not matter whether a write shows
    in every tile.
"""

from collections.abc import Iterator
from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    named_orders,
    read_at,
    reflected_table,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.at_slash_quote.walk import most_states, walked
from esolangs.runtime._program import Program

_RESTORE = "~" * 7

#: From a mark's column, heading right: the first digit turns the pointer if it
#: is the 0 ahead, and each later one if it equals the one before, which ``/``
#: carries along.  The eight paths end on the eight cells a mark spans in the
#: two table rows, none of them written on the way.
_BLOCK = ("~/^", "~/^/^/", "~~^^~~^^^^^^")
#: Where the paths end, by the three digits: columns and rows from the mark.
_BLOCK_CELLS = ((6, 5), (4, -1), (2, -5), (4, 1), (5, -5), (-1, -3), (3, -5), (5, 1))


def at_slash_quote(truth_table: str) -> str:
    """Build a ``_@/"`` tile printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        return f",{truth_table[0]}{',' * (n - 1)}^._"
    if len(kept) == 1:
        tail = "," * (n - 1 - kept[0])
        return _one_input(truth_table[0], "," * kept[0], tail)
    table = read_at(truth_table, kept, n)
    walks = _walks(table, kept, n)
    if len(kept) > 3:
        walks.append(_blocks(table, kept, n))
    walks += _split(truth_table, n)
    half = len(table) // 2
    constant = constant_span_test(table)
    # Steering saves 2^(m-1) columns and costs nine: one too many at m = 4.
    for side in range(2 if len(kept) > 4 else 0):
        if constant(side * half, (side + 1) * half):
            live = table[(1 - side) * half : (2 - side) * half]
            # The other half is constant, so ``live`` keeps every later input.
            used = essential_inputs(live, len(kept) - 1)
            live = read_at(live, used, len(kept) - 1)
            inputs = [kept[0], *(kept[i + 1] for i in used)]
            steer = (str(side), table[side * half])
            walks += _walks(live, inputs, n, steer)
    best = min(walks, key=grid_rank)
    states = min(most_states(grid_rank(best)[0]), STATES)
    if states < 2:
        return best
    orders = dict.fromkeys(map(tuple, named_orders(kept)))
    machines = (
        machine(read_at(truth_table, order[::-1], n), states) for order in orders
    )
    drawn = [
        walked(found, order, n)
        for order, found in zip(orders, machines, strict=True)
        if found is not None
    ]
    return min([best, *drawn], key=grid_rank)


def _walks(
    table: str, inputs: list[int], n: int, steer: tuple[str, str] | None = None
) -> list[str]:
    """The binary walk of ``table`` and one for each index by weighted sum."""
    # A steering input is read before the walk.
    ones = (1,) * (len(inputs) - (steer is not None))
    summed = []
    for lookup in signed_sums(WeightedLookup(ones, table)):
        weights, low, answers = lookup
        if weights[-1] < 0:
            low = 1 - len(answers) - low
            weights, answers = tuple(-w for w in weights), answers[::-1]
        # A negative weight climbs: two walks from one row read over a digit.
        rows = [sum(weights[:i]) for i in range(len(weights))]
        # The constant side ends a cell past every weight's: free or its own.
        past = answers[: len(answers) - weights[-1]][rows[-1] - low + 1 :][:1]
        if len(set(rows)) == len(rows) and (steer is None or past in ("", steer[1])):
            summed.append(SignedSum(weights, low, answers))
    return [_walk(table, inputs, n, steer, by) for by in (None, *summed)]


def _walk(
    table: str,
    inputs: list[int],
    n: int,
    steer: tuple[str, str] | None,
    lookup: SignedSum | None,
) -> str:
    """Walk ``table`` over the last of ``inputs``, which are read in order.

    ``steer`` is the first input's constant side and its output.  ``lookup``
    moves 4 a unit of a 1's weight, over the answers by weighted sum: right
    and down, or under a negative weight left and up.
    """
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    head, left, last = "~", 0, 3
    if steer is not None:
        # From (1, 1) the constant side drops to column 1 and the live one
        # crosses to column 4, where the 0 equals the 0 ahead.
        head = f"~^{reads.pop(0)}^^^|{_RESTORE}"
        head = f"{head[:4]}0{head[4:]}"
        left, last = 4, 7
    count = len(reads)
    if lookup is not None:
        *weights, final = lookup.weights
        start, spacing, offsets = left + 2, 4, [4 * weight for weight in weights]
        # The last read steps 3 onto its own copy of the table, its weight on.
        answers = lookup.outputs
        zeros, ones = answers[: len(answers) - final], answers[final:]
        begin = start - 4 * lookup.low
    else:
        start, spacing, offsets = left, 2, [2 << i for i in range(count - 1)]
        begin = start
        # The first input moves least, so it is the column's lowest bit.
        table = reflected_table(table, count)
        zeros, ones = table[: len(table) // 2], table[len(table) // 2 :]
    tail = "," * (n - 1 - inputs[-1])
    stages = [
        f"{read}{'^' * k}|" if k > 0 else f"{read}~~~~{'^' * -k}~~~~|"
        for read, k in zip(reads, offsets, strict=False)
    ]
    stages.append(f"{reads[-1]}{tail}{'^' * last}._")
    code = head + "^" * (begin - left) + _RESTORE.join(stages)

    end = start + sum(map(abs, offsets))
    cells = [" "] * (end + last + 1)
    cells[left + 1] = "0"
    cells[start : end + 1 : spacing] = zeros
    cells[start + last :: spacing] = ones
    marks = ["0", " "] * (end // 2 + 1)
    below = " " + "".join(marks[:-1])
    if steer is not None:
        marks[2], cells[begin + sum(offsets) + last - 3] = steer
    rows = ("".join(cells), "".join(marks).rstrip(), below)
    return "\n".join([code, *rows])


def _blocks(table: str, inputs: list[int], n: int) -> str:
    """Walk to a block of eight cells, then pick one by the last three inputs.

    Row 2 holds a mark ``0`` every fourth column, and blanks: a test at the
    cell before a mark, heading right, turns at a ``0``.  Four steps leave the
    cell that was written, on either heading.  The move lands on the same column
    of a block, where the straight pointer, turned left, sees equal blanks and
    the other a digit of row 1, so ``|`` joins their headings.
    """
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    steps = len(inputs) - 3
    stages = [
        f"{read}^^^^~{'^' * (4 << i)}~~~|~~~" for i, read in enumerate(reads[:steps])
    ]
    tail = "," * (n - 1 - inputs[-1])
    first, second, third = reads[steps:]
    code = (
        f"^~^^{_RESTORE}{''.join(stages)}{first}{_BLOCK[0]}/{second}{_BLOCK[1]}"
        f"{third}{tail}{_BLOCK[2]}._"
    )
    origin = 3 + 4 * steps
    rows = {1: ["0"] * len(code), 3: ["0"] * len(code)}
    last = 0
    for index, bit in enumerate(table):
        walk, block = divmod(index, 8)
        column = origin + sum(
            4 << i for i in range(steps) if walk >> (steps - 1 - i) & 1
        )
        x, y = _BLOCK_CELLS[block]
        rows[(y + 2) % 4][(column + x) % len(code)] = bit
        last = max(last, column + x)
    marks = "".join("0" if x % 4 == 0 else " " for x in range(origin + (4 << steps)))
    return "\n".join(
        [
            code,
            "".join(rows[1][: last + 1]),
            marks.rstrip(),
            "".join(rows[3][: last + 1]),
        ]
    )


def _split(truth_table: str, n: int) -> Iterator[str]:
    r"""Yield the tiles that walk two or three tables in turn.

    A stage, the pointer heading down at a blank cell of row 2, moves a 0 by
    ``4w`` down-left and a 1 ``4w`` down, then turns either back to down, so
    every test starts on one row of the tile and only the column carries.
    A walk's cell
    (:func:`~esolangs.generation.projection.split_chains`) turns a 0 west and
    leaves a 1 east; the instruction pointer then laps a small octagon
    (``_CIRCLE``), four cells a lap, until ``\`` runs the backquote that way,
    one left of the walk's cells or one right of them.  From there the next
    walk starts, a half of its table each side of all the cells before.

    Row 0 is code, row 1 the tables and backquotes, row 2 the reads and
    row 3 the marks.  The turns into and out of the circles stand in columns
    the data pointer never reaches.  A walk's laps read every fourth column,
    and miss the backquotes of the walk before but not of the one before that:
    hence three tables at most.
    """
    for tables in split_chains(truth_table, n):
        if len(tables) > 3:
            return
        used, stages = 0, []
        for at, table in enumerate(tables):
            width = len(table).bit_length() - 1
            kept = essential_inputs(table, width)
            own = [i - 1 for i in kept[1:]] if at else kept
            reads = _reads(own, width - (at > 0))
            stages.append((read_at(table, kept, width), reads))
            used += bool(own)
        # The east backquote needs a later input: it is a stride or more off.
        if used == len(tables):
            yield _chain(stages)


def _reads(kept: list[int], count: int) -> str:
    """A walk's stages: the kept inputs move, most significant first."""
    weight = {i: 4 << rank for rank, i in enumerate(reversed(kept))}
    return "".join(
        f",|{'^' * weight[i]}{'|' * 7}" if i in weight else "," for i in range(count)
    )


#: The pointer's circle, from the column after a walk's code.  It runs
#: east along row 0 and west along row 3, each corner a backquote; ``'`` steps
#: the code over the first.  ``\\`` on row 3 leaves by the inner backquotes and
#: the one past the east side.
_CIRCLE = (
    (-1, 0, "'`"),
    (8, 0, "``"),
    (9, 1, "`"),
    (9, 2, "`"),
    (0, 3, "`\\ ^^^ ^`"),
    (-1, 2, "``"),
    (-1, 1, "``"),
)


#: A walk's end: onto its cell of row 1, then west from a blank or east.
_TURN = "~~~~^~~^^||||^"
#: How far west of its test a walk starts whose cells are tested in turn: its
#: backquotes and the ``0`` then stand clear of them.
_CLEAR = 5


def _chain(stages: list[tuple[str, str]]) -> str:
    """Lay out the walks; a later table is indexed by the bit, then its inputs."""
    cells: dict[tuple[int, int], str] = {}
    # Column 0 is the first walk's start; ``west`` and ``east`` are its ends.
    (first, code), *later = stages
    east, west = 0, -4 * (len(first) - 1)
    starts, halves = [east], [first]
    texts = [f"~~^^{code}"]
    for at, (table, reads) in enumerate(later, 1):
        # The walk before this one, tested in turn.
        for start, half in zip(starts, halves, strict=True):
            for index, value in enumerate(reversed(half)):
                if value == "1":
                    cells[start - 4 * index + 2, 1] = "0"
        clear = _CLEAR * (at < len(later))
        small = len(table) // 2
        gap = 4 * (at > 1) + 3 * bool(clear)
        starts = [west - 4 - clear, east + 4 * small + gap]
        halves = [table[:small], table[small:]]
        # A 0 ahead keeps the west pointer's heading; the backquotes stop both.
        cells[starts[0] + clear - 1, 1] = "0"
        cells[starts[0] + clear + 1, 1] = "`"
        cells[starts[1] + clear - 1, 1] = "`"
        for start in starts:
            cells.update({(start - 4 * index, 3): "0" for index in range(small)})
        west, east = starts[0] - 4 * (small - 1), starts[1]
        texts[-1] += _TURN
        texts.append(f"^||||{'^' * clear}~~~~~~^{reads}")
    texts[-1] += "~~~~^~~^^._"
    for start, half in zip(starts, halves, strict=True):
        for index, value in enumerate(reversed(half)):
            cells[start - 4 * index + 2, 1] = value
    cells.update({(-4 * index, 3): "0" for index in range(len(first))})

    head, *middle, tail = texts
    x = max(len(head), east + 3)
    code_at = [(0, head)]
    for text in (*middle, tail):
        for dx, y, turns in _CIRCLE:
            cells.update({(x + 1 + dx + i, y): c for i, c in enumerate(turns)})
        code_at.append((x + 11, text))
        x += 11 + len(text)
    width = max(x, x - len(tail) + 1 - west)
    for start, text in code_at:
        cells.update({(start + i, 0): c for i, c in enumerate(text)})
    rows = [[" "] * width for _ in range(4)]
    for (column, y), char in cells.items():
        rows[y][column % width] = char
    # Row 0 keeps its blanks: it is the tile's width.
    return "\n".join(["".join(rows[0]), *("".join(row).rstrip() for row in rows[1:])])


def _one_input(first: str, lead: str, tail: str) -> str:
    """Print the one essential input, or its complement when ``first`` is 1."""
    if first == "1":
        # A 1 equals the literal ahead and turns onto the 0 below it.
        reads = f"{lead},"
        return f"{reads[0]}1{reads[1:]}|{tail}^._\n 0"
    if not tail:
        return f"{lead},._"
    return f"{lead},^{tail}~~~~^._"


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
