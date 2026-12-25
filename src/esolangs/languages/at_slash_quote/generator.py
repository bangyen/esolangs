"""``_@/"`` Boolean program generator: the data pointer walks to a table cell.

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

From six inputs or so the last two to four pick one of 4, 8 or 16 table rows
instead, and the code runs back along a second row (:func:`_folded`).  A table a
small state machine answers is walked by one block a state
(:func:`~esolangs.languages.at_slash_quote.walk.walked`).

An ignored input is read into a cell the next read overwrites, or after the
last test.

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, 20(T/16+4) from n=13; n=4 parity:
    104 chars, n=10 random 1847: 1,903 chars.

Decisions:
    A table has no subtrees to share.  The walk reads no cell of another tile
    that an earlier read changed, so it does not matter whether a write shows
    in every tile.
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
    folded = [_folded(table, kept, n, k) for k in (2, 3, 4) if k <= len(kept)]
    drawn = [_binary(table, kept, n), *folded]
    best = min(drawn, key=grid_rank)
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


def _folded(table: str, inputs: list[int], n: int, climb: int) -> str:
    """Walk to a column, then climb to one of ``2^climb`` rows by the last inputs.

    Two rows below the answers alternate digits, so a test there knows the cell
    ahead, and ``|`` joins the two headings after a move of k left.  Steps right
    and left take the pointer down to that row again.  Higher up the cell ahead
    is the digit before, which ``/^`` carries along.  With c turns so far, w
    steps on headings 5 + c and 7 + c climb w(2 - c): with the weights below the
    sums are the rows, up to four tests.  The last starts on 5 + c, whose next
    cell is on no way to its answer.  The code runs right along the first row,
    then down the last column and left along the last row.
    """
    steps = len(inputs) - climb
    span, base = 1 << steps, (1 << climb) + 1
    height = base + 3
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    reads[-1] += "," * (n - 1 - inputs[-1])
    moves = [span >> (i + 1) for i in range(steps)]
    weights = [max(1, 1 << climb >> (i + 2)) for i in range(climb)]
    code = "~~~~~^^^~~~~~"
    for read, k in zip(reads, moves, strict=False):
        down = "^" * (k % height)
        code += f"~{read}{down}~~{'^' * k}~~~{down}~|"
    code += f"{reads[steps]}~~~{'~~' * (climb % 2 == 0)}"
    for i, (read, k) in enumerate(zip([*reads[steps + 1 :], ""], weights, strict=True)):
        half = "/^" * k if read else "^"
        # The headings swap order each time, so no turn is needed between tests.
        code += (
            f"{half}{'~' * (2 if (climb - i) % 2 else 6)}{half}{'/' * bool(read)}{read}"
        )
    code += "._"
    # An even width, so that the marks alternate across the tile's edge too.
    width = max(span + 4, (len(code) + 5) // 2 + 1 & ~1)
    rows = [[" "] * width for _ in range(height)]
    for x in range(-4 - span, -1):
        rows[base][x], rows[base + 1][x] = "01"[x % 2], "10"[x % 2]
    for index, answer in enumerate(table):
        bits = [index >> i & 1 for i in reversed(range(len(inputs)))]
        x, y, turns = -3, base, 0
        for bit, k in zip(bits, moves, strict=False):
            x -= k * (bit != x % 2)
        before = 1 - x % 2
        for bit, k in zip(bits[steps:], weights, strict=True):
            turns += bit == before
            before = bit
            for heading in (5, 7):
                dx, dy = _STEP[(heading + turns) % 8]
                x, y = x + k * dx, y + k * dy
        rows[y][x % width] = answer
    turn = width - 2
    rows[0][:turn] = code[:turn].ljust(turn)
    rows[-1][:turn] = code[turn:].ljust(turn)[::-1]
    for y, x in ((0, turn), (1, turn + 1), (base + 1, turn + 1), (base + 2, turn)):
        rows[y][x] = "`"
    return "\n".join("".join(row).rstrip() for row in rows)


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
