"""EGL Boolean program generator: a painted grid indexed by weighted guards.

The table is painted in the last of three rows, under one for reads and one for
their counters, and folded into blocks of three (:func:`_columns`).  An input's
``(-...)`` guard runs once when the bit is 1 and walks right by its low weight or
down by its high one, with no branch.
Inputs may weigh by a sum that decides the table, of either sign, over a row of
answers by sum (:func:`_summed`).
Two cells one above the other can instead hold four rows (:func:`_stacked`): the
last two live inputs add to them rather than walk, and a nest of guards counts
them down, writing the answer under the read cell.  An empty cell costs nothing,
as the painting passes it by (n=12 random 1847: 4,619 -> 4,088 chars).
Up to nine inputs a cell of two rows, as 0, 1, 2 or -1, is shorter
(:func:`_paired`): the last live input adds 1 to it, and four guards count it down.
A table that few states answer is one loop over the inputs (:func:`_walked`;
two adjacent ones at n=12: 8,156 -> 115 chars, 2026-12-26).

Size:
    O(T) chars: at most one a row, the walks' T/2 and the decoder's, from n=6.
    n=10 parity: 102 chars, n=10 and: 110 chars, n=10 random 1847: 1,362 chars.

Decisions:
    An indexed row is a cell or half of one, with no subtrees to fold or share.
    Three rows a cell cost as much: eight values average 2 in magnitude.
    Retired for the 12 benchmark tables' bar of 10%: two numbers' bits in step
    saved 4.5% on one table, a constant half as a guard and two tables in turn
    nothing.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import WeightedLookup, input_weights, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.tape_walk import cancelled, walk_answer, walk_loop
from esolangs.generation.wrap import balance_score, balance_width
from esolangs.runtime._program import Program

#: Read a bit into the cell, leaving the counter below it at 0.
_SUB = "v" + "+" * 6 + "(-^" + "-" * 8 + "v)^"


def _windows() -> str:
    """Return a string with every four rows at one of the places 0, 4 to 17 and 20.

    The de Bruijn cycle has 0000 first.  Counting from 0, its 14 words from
    word 10 on stand at 4 to 17, 0000 at 10; word 8 starts with the digit that
    run ends in, so it follows at 20, and word 9 goes ahead.
    """
    cycle = de_bruijn(4)[:16] * 2
    return cycle[9:13] + cycle[10:27] + cycle[9:12]


_WINDOWS = _windows()


def _pairs() -> dict[str, tuple[int, int]]:
    """Return the two cells for each four rows, whose place is ``a + 5 b + 10``.

    ``b`` is a fifth of the place less 10, rounded, but 0 at 3: the places used
    are those of the 16 cheapest pairs.
    """
    pairs = {}
    for at in (0, *range(4, 18), 20):
        place = at - 10
        b = (abs(place) + 1) // 5 * (1 if place > 0 else -1)
        pairs[_WINDOWS[at : at + 4]] = place - 5 * b, b
    return pairs


def _countdown() -> str:
    """Count cell a down along the windows, the entry passed kept above it."""
    steps = {"00": "", "11": "", "01": "^+v", "10": "^-v"}
    nest = "".join("(-" + steps[a + b] for a, b in pairwise(_WINDOWS))
    return nest + ")" * (len(_WINDOWS) - 1)


#: A pair is the window at its cell's value of 0011, and the window at -1 is 10.
_PAIRS = {"00": "", "01": "+", "11": "++", "10": "-"}
#: From a cell of v in -1..3, write entry v + 1 of 10011 above it and print it.
_UNPAIR = "vv+^+v(-^-v(-(-^+v(-))))^="


def egl(truth_table: str, width: int | None = None) -> str:
    """Build an EGL program computing ``truth_table``; ``width`` wraps it."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _wrap("2,1:" + "x" * n + ">" + "+" * int(bit) + "=", width)
    lookup = input_weights(truth_table, n)
    programs = [
        _looked_up(lookup),
        _paired(lookup),
        _stacked(lookup),
        _summed(lookup),
        _walked(truth_table, n),
    ]
    return min(
        (_wrap(program, width) for program in programs if program is not None),
        key=grid_rank,
    )


def _grid(
    cells: Sequence[str],
    columns: int,
    moves: Sequence[str],
    answer: str = "vv=",
    start: int = 0,
) -> str:
    """Paint ``cells`` in blocks, make each input's move where it is 1, and answer.

    A block is three rows, painted there and back in turn.
    """
    rows = [
        ">".join(cells[at : at + columns])
        if at // columns % 2 == 0
        else "<".join(reversed(cells[at : at + columns]))
        for at in range(0, len(cells), columns)
    ]
    # An even count of blocks ends in column 0, an odd one in the bottom right
    # corner: reflecting one way or both goes home.
    home = "%^<" if len(rows) % 2 else "_^"
    paint = f"{columns},{3 * len(rows)}:vv{'vvv'.join(rows)}{home}"
    reads = "".join(f"x{_SUB}(-{move})" if move else "x" for move in moves)
    return paint + ">" * start + reads + answer


def _columns(size: int) -> int:
    """The columns that cost least for a power of two of cells: 5 a block."""
    levels = size.bit_length() - 1
    return 1 << min(levels, (levels + 3) // 2)


def _move(weight: int, columns: int, rows: int = 3) -> str:
    """Move right or left, or down the ``rows`` of a block."""
    if weight >= columns:
        return "v" * rows * (weight // columns)
    return "<" * -weight + ">" * weight


def _units(table: str) -> list[str]:
    """One cell a row: an increment for a one."""
    return ["+" if bit == "1" else "" for bit in table]


def _looked_up(lookup: WeightedLookup) -> str:
    """Paint a cell a row and walk to the inputs' row."""
    weights, table = lookup
    columns = _columns(len(table))
    moves = [_move(weight, columns) for weight in weights]
    return _grid(_units(table), columns, moves)


def _paired(lookup: WeightedLookup) -> str | None:
    """Paint a cell two rows; the last live input adds 1 to pick between them.

    None for one live input: the way home needs a second column.
    """
    weights, table = lookup
    if len(table) < 4:
        return None
    cells = [_PAIRS[table[at : at + 2]] for at in range(0, len(table), 2)]
    columns = _columns(len(cells))
    moves = [
        "vv+^^" if weight == 1 else _move(weight // 2, columns) for weight in weights
    ]
    return _grid(cells, columns, moves, _UNPAIR)


def _stacked(lookup: WeightedLookup) -> str | None:
    """Paint two cells a column for four rows; a cell of 0 is passed by for nothing.

    The last two live inputs add 2 and 1 to the upper cell, and five times the
    lower joins them.  None under four columns.
    """
    weights, table = lookup
    if len(table) < 16:
        return None
    pairs = _pairs()
    cells = [pairs[table[at : at + 4]] for at in range(0, len(table), 4)]
    columns = _columns(len(cells))
    paint, low = ["vv"], 0
    for at in range(len(cells)):
        if at and at % columns:
            paint.append("<" if at // columns % 2 else ">")
        elif at:
            # Down to the next block's upper cell, or from upper to upper.
            paint.append("vvv" if low else "vvvv")
            low = 0
        # Every other block is painted right to left.
        pair = cells[at ^ (columns - 1) if at // columns % 2 else at]
        for row in (low, 1 - low):
            if value := pair[row]:
                paint.append(("^" if low else "v") * (row != low))
                paint.append(("+" if value > 0 else "-") * abs(value))
                low = row
    blocks = len(cells) // columns
    home = "%<" if blocks % 2 else "_"
    paint.append(home + "^" * (2 - low))
    moves = [
        "vv" + "+" * weight + "^^"
        if weight in (1, 2)
        else _move(weight // 4, columns, 4)
        for weight in weights
    ]
    reads = "".join(f"x{_SUB}(-{move})" if move else "x" for move in moves)
    answer = f"vvv++(-^+++++v)^{_countdown()}^="
    return f"{columns},{4 * blocks}:{''.join(paint)}{reads}{answer}"


def _summed(lookup: WeightedLookup) -> str | None:
    """Paint a cell a sum of the live inputs, or None without a sum of fewer cells."""
    live = [at for at, weight in enumerate(lookup.weights) if weight]
    if (found := signed_sum(lookup.table, len(live))) is None:
        return None
    moves = [""] * len(lookup.weights)
    for at, weight in zip(live, found.weights, strict=True):
        moves[at] = _move(weight, len(found.outputs))
    return _grid(_units(found.outputs), len(found.outputs), moves, start=-found.low)


#: Brainfuck's loop, read and print in EGL.
_FROM_BRAINFUCK = str.maketrans("[],.", "()x=")


def _walked(table: str, n: int) -> str | None:
    """Run a state machine in a five-cell row, one loop pass an input.

    A ``)`` tests its ``(``'s cell and keeps the pointer, so balanced
    brainfuck (:func:`~esolangs.generation.tape_walk.walk_loop`)
    runs as it is; ``=`` prints the answer cell's number.
    """
    if (found := machine(table)) is None:
        return None
    body = ">>>>" + "+" * n + walk_loop(found) + walk_answer(found) + "."
    return "5,1:" + cancelled(body).translate(_FROM_BRAINFUCK)


def _wrap(program: str, width: int | None) -> str:
    """Fold the body without splitting the dimension header."""
    if width is None:
        return program
    header, rest = program.split(":", 1)
    header += ":"
    room = max(1, width)
    first = max(0, room - len(header))
    rows = [header + rest[:first]]
    rows.extend(rest[start : start + room] for start in range(first, len(rest), room))
    return "\n".join(rows)


def _balance(default: str) -> str:
    """Return the fold at the balanced width, never narrower than the header.

    The neighbouring widths and ``floor - 1`` never won on 564 tables at
    n=1..12 (``[ablations.balance_width_search]``).
    """
    floor = len(default.partition(":")[0]) + 1
    return min(
        default, _wrap(default, max(floor, balance_width(default))), key=balance_score
    )


def egl_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return egl(request.table, request.width)


def egl_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
