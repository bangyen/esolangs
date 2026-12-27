r"""``_@/"`` Boolean program generator: the data pointer walks to a table cell.

The instruction pointer runs once along the tile's first row.  A read test
``,|`` at an even column x of row 2 faces down-right at a ``0``, so a 0 turns
the data pointer down and a 1 leaves it diagonal: after k ``^`` it stands at x
or x + k.  With 4 | k that is row 2 again, where a second ``|`` turns only the
diagonal pointer and seven ``~`` restore the heading.  The last test moves 3
to the table in row 1.  The first starts in row 0, so it moves 2, or 5 where it
is the last too.  For 0110:

    ~,|^^|~~~~~~~,|^^^._
    0011 0
    0 0
     0 0

From six inputs the last two pick one of four table rows instead, and the code runs
back along a second row (:func:`_climbed`).
A table a small state machine answers is walked by one block a state
(:func:`~esolangs.languages.at_slash_quote.walk.walked`).

An ignored input is read into a cell the next read overwrites, or after the
last test.

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, 2T+32 from n=9; n=4 parity:
    104 chars, n=10 random 1847: 2,083 chars.

Decisions:
    A table has no subtrees to share.  The walk reads no cell of another tile
    that an earlier read changed, so it does not matter whether a write shows
    in every tile.  No ``\`` executes a ``'``: the page says only "Skip the
    next instruction.", not what a quote run through a backslash skips.
"""

from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import (
    essential_inputs,
    read_at,
    reflected_table,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.at_slash_quote.walk import most_states, walked
from esolangs.runtime._program import Program

_RESTORE = "~" * 7

#: ``(dx, dy)`` by heading, clockwise from right.
_STEP = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))


def at_slash_quote(truth_table: str) -> str:
    """Build a ``_@/"`` tile printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        return f",{answer}{',' * (n - 1)}^._"
    kept = essential_inputs(truth_table, n)
    table = read_at(truth_table, kept, n)
    best = _binary(table, kept, n)
    if len(kept) > 4:
        best = min(best, _climbed(table, kept, n), key=grid_rank)
    # The last input is the machine's first: the pointer climbs from it.
    backwards = read_at(truth_table, kept[::-1], n)
    states = min(most_states(grid_rank(best)[0]), STATES)
    if states > 1 and (found := machine(backwards, states)) is not None:
        best = min(best, walked(found, kept, n), key=grid_rank)
    return best


def _binary(table: str, inputs: list[int], n: int) -> str:
    """Move input i by ``2 << i``, the last one onto its half of the table."""
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    offsets = [2 << i for i in range(len(inputs) - 1)]
    stages = [f"{read}{'^' * k}|" for read, k in zip(reads, offsets, strict=False)]
    # On to the answers in row 1: from row 2, or row 0 where one input is all.
    last = 3 if offsets else 5
    stages.append(f"{reads[-1]}{',' * (n - 1 - inputs[-1])}{'^' * last}._")
    # The first input moves least, so it is the column's lowest bit.
    table = reflected_table(table, len(inputs))
    half = len(table) // 2
    cells = [" "] * (2 * half - 1 + last)
    cells[1] = "0"
    cells[:-last:2] = table[:half]
    cells[last::2] = table[half:]
    marks = "0 " * half
    code = "~" + _RESTORE.join(stages)
    return "\n".join([code, "".join(cells), marks.rstrip(), f" {marks[:-1]}"])


def _places(steps: int, start: int = 0) -> list[tuple[int, int, int]]:
    """Return where each row of ``steps`` + 2 inputs ends: column, row and turns.

    The walk starts at column ``start`` of row 5.
    """
    ends = []
    for index in range(4 << steps):
        x, y, turns = start, 5, 0
        for i in range(steps):
            if (index >> (steps + 1 - i) & 1) != x % 2:
                x -= 1 << (steps - 1 - i)
        # The cell ahead: the digit under the start, then the digit read before.
        before = 1 - x % 2
        for bit in (index >> 1 & 1, index & 1):
            turns += bit == before
            before = bit
            for heading in (5, 7):
                dx, dy = _STEP[(heading + turns) % 8]
                x, y = x + dx, y + dy
        ends.append((x, y, turns))
    return ends


def _walk_left(reads: list[str], height: int) -> str:
    """Return code from two rows of alternate digits to a row's cell, by ``reads``.

    A test there knows the cell ahead, so each input but two steps left or not, and
    ``|`` joins the two headings after the move.  Steps right and left take the
    pointer down to that row again.  The last two are each a step up on either side
    of a turn, and ``/^`` carries along the digit before, which is ahead there.
    """
    code = ""
    for left, read in enumerate(reads[:-2]):
        move = 1 << (len(reads) - 3 - left)
        down = "^" * (move % height)
        code += f"~{read}{down}~~{'^' * move}~~~{down}~|"
    return f"{code}{reads[-2]}~~~~~/^~~~~~~/^/{reads[-1]}^~~^"


def _framed(rows: list[list[str]], code: str, start: int = 0, end: int = 0) -> str:
    """Draw ``code`` from ``start`` along the first row, back to ``end`` on the last."""
    turn, last = len(rows[0]) - 2, len(rows) - 1
    corners = ((0, turn), (1, turn + 1), (last - 1, turn + 1), (last, turn))
    for row, column in corners:
        rows[row][column] = "`"
    first = turn - start
    rows[0][start:turn] = code[:first].ljust(first)
    rows[last][end:turn] = code[first:].ljust(turn - end)[::-1]
    return "\n".join("".join(row).rstrip() for row in rows)


def _climbed(table: str, inputs: list[int], n: int) -> str:
    """Walk to a column, then climb to one of four rows by the last two inputs."""
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    reads[-1] += "," * (n - 1 - inputs[-1])
    span = 1 << (len(inputs) - 2)
    code = f"~~~~~^^^~~~~~{_walk_left(reads, 8)}._"
    # An even width, so that the digits alternate across the tile's edge too.
    width = max(span + 4, (len(code) + 5) // 2 + 1 & ~1)
    rows = [[" "] * width for _ in range(8)]
    for x in range(-4 - span, -1):
        rows[5][x], rows[6][x] = "01"[x % 2], "10"[x % 2]
    for (x, y, _), answer in zip(_places(len(inputs) - 2, -3), table, strict=True):
        rows[y][x % width] = answer
    return _framed(rows, code)


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
