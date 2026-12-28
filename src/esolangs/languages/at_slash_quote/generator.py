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

From six inputs the last two pick one of four table rows instead, and the code runs
back along a second row (:func:`_climbed`).  From nine or so four rows share a letter
there, which is carried to a decoder that compares it with all sixteen, and the last
two inputs pick there (:func:`_lettered`).
Up to ten inputs or so that tile is as wide as half its code, which then runs along
four rows instead of two (:func:`_lettered4`).
From thirteen inputs two bands of four letter rows, the first input picking one, halve
its width (:func:`_lettered8`).
A table a small state machine answers is walked by one block a state
(:func:`~esolangs.languages.at_slash_quote.walk.walked`).

An ignored input is read into a cell the next read overwrites, or after the
last test.

Size:
    O(T) generic: 4(T+10n-4) cells from n=2, 9(T/16+31) from n=12,
    15(T/32+37) from n=13; n=4 parity:
    104 chars, n=10 random 1847: 1,040 chars.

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

#: Race the letters tile whose code runs along four rows (:func:`_lettered4`).
FOUR_CODE_ROWS = True

#: Race the letters tile with two stacked bands of letter rows (:func:`_lettered8`).
TWO_BANDS = True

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
        drawn = _climbed(table, kept, n), _lettered(table, kept, n)
        best = min(best, *drawn, key=grid_rank)
    # The last input is the machine's first: the pointer climbs from it.
    backwards = read_at(truth_table, kept[::-1], n)
    states = min(most_states(grid_rank(best)[0]), STATES)
    if states > 1 and (found := machine(backwards, states)) is not None:
        best = min(best, walked(found, kept, n), key=grid_rank)
    four = _lettered4(table, kept, n) if FOUR_CODE_ROWS and len(kept) > 4 else None
    if four is not None:
        best = min(best, four, key=grid_rank)
    eight = _lettered8(table, kept, n) if TWO_BANDS and len(kept) >= 8 else None
    if eight is not None:
        best = min(best, eight, key=grid_rank)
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


def _places(steps: int, start: int = 0, row: int = 5) -> list[tuple[int, int, int]]:
    """Return where each row of ``steps`` + 2 inputs ends: column, row and turns.

    The walk starts at column ``start`` of ``row``.
    """
    ends = []
    for index in range(4 << steps):
        x, y, turns = start, row, 0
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


#: Every three digits stand somewhere in it, so in two copies taken turn about every
#: three stand twice, the second time under the other fourth digit.
_THREES = "0001011100"
#: The decoder's columns, and the letter over each of the 16.
_DECODER, _LETTERS = 21, "ABCDEFGHIJKLMNOP"
#: A letter by the answers of its four rows, as the last two inputs find them.
_LETTER = {
    f"{at % 2}{_THREES[at // 2 + 2]}{_THREES[at // 2 + 1]}{_THREES[at // 2]}": letter
    for at, letter in enumerate(_LETTERS)
}


def _lettered(table: str, inputs: list[int], n: int) -> str:
    """Store four rows a letter, and carry the row's letter to one decoder.

    All inputs but two find the letter: each steps left on rows 5 and 6, whose
    alternate digits a test compares with, and the last two of them climb to one of
    four rows.  The pointer leaves there on one of three headings, so the letter goes
    down to row 7, where all three find it again.  A loop up the first column takes it
    left along that row until it meets its like, which turns it up into the wall that
    ends the loop.  There the last two inputs pick one of four answers.
    """
    steps = len(inputs) - 4
    span = 1 << steps
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    letters = [_LETTER[table[at : at + 4]] for at in range(0, len(table), 4)]
    places = _places(steps)
    # The letter's way down drifts a column a row, and the search takes two more.
    right = max(x + (1 - turns) * (6 - y) for x, y, turns in places) + 4

    code = f"~~~~{'^' * (right - 3)}~^^^^~~~~~{_walk_left(reads[:-2], 9)}~~"
    # Down until the cell ahead is a quote, which skips every command after it: a
    # ``'`` run through ``\`` skips, two stated rules composed, which the page
    # re-audit of 2026-12-27 rules settled (notes/reaudit-20261227/README.md).
    code += "\\/\\^" * 6
    # All headings turn left; then from two columns right, left to the letter.
    code += "~||~~~~^~^~~~" + "\\'^" * 3
    tail = f"`^~{reads[-2]}^^{reads[-1]}{',' * (n - 1 - inputs[-1])}^^._"

    width = max(right + span + 1 + _DECODER, len(tail) + 2, (len(code) + 8) // 2)
    rows = [[" "] * width for _ in range(9)]

    def write(row: int, column: int, text: str) -> None:
        rows[row][column : column + len(text)] = text

    zeros, start = "0" * (_DECODER - 1), width - right
    write(1, 1, tail)
    write(2, 1, "".join(digit * 2 for digit in _THREES))
    write(3, 1, zeros)
    write(4, 1, "01" * len(_THREES))
    write(5, 1, zeros)
    write(6, 1, "`" * len(_LETTERS))
    write(7, 1, _LETTERS + "'" * (width - 1 - len(_LETTERS)))
    for x in range(-span - 1, 2):
        rows[5][start + x], rows[6][start + x] = "01"[x % 2], "10"[x % 2]
    for (x, y, _), letter in zip(places, letters, strict=True):
        rows[y][start + x] = letter
    # The loop runs up, and its quote skips the cell it was entered by.
    for row, command in zip((0, 2, 3, 4, 7, 8), "^\\/|`'", strict=True):
        rows[row][0] = command
    rows[8][1] = "`"
    return _framed(rows, code, 1, 2)


def _lettered8(table: str, inputs: list[int], n: int) -> str | None:
    r"""Draw :func:`_lettered` with two bands of letter rows; the first input picks one.

    Letters stand on rows 1 to 4 above the digits of rows 5 and 6, and on rows 7 to
    10 above a second copy of them on rows 11 and 12; the decoder is six rows lower
    on a 15-row tile, so the letters take half the width.  The first kept input is
    read facing a fixed ``0`` down-left of the test, so the data pointer heads
    down-left or left; six ``^`` put it on either band's digit row in the same
    column, where the digits are equal down-left on the lower band only, so one
    ``|`` joins the two headings.  The walk, the climb and the decoder are
    :func:`_lettered`'s; the way down to the quote row is twice as long and relies,
    as there, on a ``'`` run through ``\`` skipping, which the page re-audit of
    2026-12-27 rules settled.  None where a letter would fall on a drawn cell.
    """
    steps = len(inputs) - 5
    span = 1 << steps
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    letters = [_LETTER[table[at : at + 4]] for at in range(0, len(table), 4)]
    places = _places(steps) + _places(steps, row=11)
    right = max(6, max(x + (1 - turns) * (12 - y) for x, y, turns in places) + 4)

    code = f"~~~~{'^' * (right - 5)}~~{'^' * 10}~~~~~{reads[0]}^^^^^^|~~~~~~"
    code += _walk_left(reads[1:-2], 15) + "~~"
    code += "\\/\\^" * 12
    code += "~||~~~~^~^~~~" + "\\'^" * 3
    tail = f"`^~{reads[-2]}^^{reads[-1]}{',' * (n - 1 - inputs[-1])}^^._"

    width = max(right + span + 1 + _DECODER, len(tail) + 2, (len(code) + 8) // 2)
    rows = [[" "] * width for _ in range(15)]

    def write(row: int, column: int, text: str) -> None:
        rows[row][column : column + len(text)] = text

    zeros, start = "0" * (_DECODER - 1), width - right
    write(7, 1, tail)
    write(8, 1, "".join(digit * 2 for digit in _THREES))
    write(9, 1, zeros)
    write(10, 1, "01" * len(_THREES))
    write(11, 1, zeros)
    write(12, 1, "`" * len(_LETTERS))
    write(13, 1, _LETTERS + "'" * (width - 1 - len(_LETTERS)))
    for x in range(-span - 1, 2):
        for row in (5, 11):
            rows[row][start + x], rows[row + 1][start + x] = "01"[x % 2], "10"[x % 2]
    # The band test's digit, down-left of its read, six columns right of the walk.
    rows[6][start + 5] = "0"
    for (x, y, _), letter in zip(places, letters, strict=True):
        if not 0 < y < 11 or y in (5, 6) or rows[y][start + x] != " ":
            return None
        rows[y][start + x] = letter
    for row, command in zip((0, 8, 9, 10, 13, 14), "^\\/|`'", strict=True):
        rows[row][0] = command
    rows[14][1] = "`"
    return _framed(rows, code, 1, 2)


#: Cells the instruction pointer may cross without effect.
_NOOPS = frozenset("ABCDEFGHIJKLMNOP01 ")


def _lettered4(table: str, inputs: list[int], n: int) -> str | None:
    """Draw :func:`_lettered` on an 11-row tile whose code runs along four rows.

    Up to ten inputs or so the letters' tile is as wide as half its code.  Here the
    code runs right along row 0, down the right edge and left along a new row 9,
    up a blank column left of the letters (the quote row's own quote skips it, and
    the tile's top edge wraps) to a new row 10, right along it, and down the edge
    and left along row 8 into the unchanged decoder.  The data pointer's moves down
    are taken modulo 11.  None where no width up to 400 past the data fits.
    """
    steps = len(inputs) - 4
    span = 1 << steps
    reads = ["," * (b - a) + "|" for a, b in pairwise([-1, *inputs])]
    letters = [_LETTER[table[at : at + 4]] for at in range(0, len(table), 4)]
    places = _places(steps)
    right = max(x + (1 - turns) * (6 - y) for x, y, turns in places) + 4

    # To row 5, right + 1 columns left of the start: down-left 5 on 11 rows.
    code = f"~~~^^^^^~{'^' * (right - 2)}~~~~~~{_walk_left(reads[:-2], 11)}~~"
    code += "\\/\\^" * 6
    code += "~||~~~~^~^~~~" + "\\'^" * 3
    tail = f"`^~{reads[-2]}^^{reads[-1]}{',' * (n - 1 - inputs[-1])}^^._"
    data = right + span + 1 + _DECODER
    for width in range(max(data, len(tail) + 2) + 3, data + 400):
        if drawn := _four_rows(width, right, span, letters, places, tail, code):
            return drawn
    return None


def _four_rows(
    width: int,
    right: int,
    span: int,
    letters: list[str],
    places: list[tuple[int, int, int]],
    tail: str,
    code: str,
) -> str | None:
    """Return the four-code-row tile ``width`` wide, or None where it does not fit."""
    turn = width - 3
    rows = [[" "] * width for _ in range(11)]

    def write(row: int, column: int, text: str) -> None:
        rows[row][column : column + len(text)] = text

    zeros, start = "0" * (_DECODER - 1), width - right - 2
    write(1, 1, tail)
    write(2, 1, "".join(digit * 2 for digit in _THREES))
    write(3, 1, zeros)
    write(4, 1, "01" * len(_THREES))
    write(5, 1, zeros)
    write(6, 1, "`" * len(_LETTERS))
    write(7, 1, _LETTERS + "'" * (turn - 1 - len(_LETTERS)))
    for x in range(-span - 1, 2):
        rows[5][start + x], rows[6][start + x] = "01"[x % 2], "10"[x % 2]
    for (x, y, _), letter in zip(places, letters, strict=True):
        if not 0 <= start + x <= turn:
            return None
        rows[y][start + x] = letter
    for row, command in zip((0, 2, 3, 4, 7, 8), "^\\/|`'", strict=True):
        rows[row][0] = command
    rows[8][1] = "`"
    # The way up: column c blank on rows 1 to 4, a no-op at (5, c + 1), a quote at
    # (7, c + 3).
    blank = (1, 2, 3, 4)
    c = next(
        (
            c
            for c in range(_DECODER, turn - 10)
            if all(rows[r][c] == " " for r in blank)
            and rows[5][c + 1] in _NOOPS
            and rows[7][c + 3] == "'"
        ),
        None,
    )
    if c is None:
        return None
    # The right edge's ways down cross only no-ops.
    if any(rows[r][turn + 1] not in _NOOPS for r in range(1, 7)):
        return None
    if any(rows[r][turn + 2] not in _NOOPS for r in range(3, 8)):
        return None
    left = c + 5
    corners = [
        *((0, turn), (2, turn + 2), (8, turn + 2), (9, turn + 1)),
        *((9, left), (4, c), (1, c), (10, left - 3)),
        *((10, turn), (0, turn + 1), (7, turn + 1), (8, turn)),
    ]
    for r, x in corners:
        if rows[r][x] != " ":
            return None
        rows[r][x] = "`"
    # The code's cells in order; the two crossings of its own path stay blank.
    holes = {(0, left - 4), (8, left - 1)}
    runs = [
        [(0, x) for x in range(1, turn)],
        [(9, x) for x in range(turn, left, -1)],
        [(10, x) for x in range(left - 2, turn)],
        [(8, x) for x in range(turn - 1, 1, -1)],
    ]
    at = 0
    for run in runs:
        for i, (r, x) in enumerate(run):
            if at == len(code):
                break
            if (r, x) in holes:
                continue
            # A quote or backslash skips the next cell, so it never ends a run.
            last = i + 1 == len(run) or run[i + 1] in holes
            if last and code[at] in "\\'":
                continue
            if rows[r][x] != " ":
                return None
            rows[r][x] = code[at]
            at += 1
    if at < len(code):
        return None
    return "\n".join("".join(row).rstrip() for row in rows)


def at_slash_quote_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return at_slash_quote(request.table)
