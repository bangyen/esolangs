"""EGL Boolean program generator: a painted grid indexed by weighted guards.

The table is painted in the last of three rows, under one for reads and one for
their counters, and folded into blocks of three (:func:`_columns`).  A read's
count toggles the counter below it through a temp in a spare column, so the
counter holds its parity: 48 or 0 leaves 0 and 49 or 1 leaves 1, the page's
"a user defined value" leaving open which a read gives (:func:`_parity`).  An
input's ``(-...)`` guard on the counter runs once when the bit is 1 and walks
right by its low weight or down by its high one, with no branch.
Inputs may weigh by a sum that decides the table, of either sign, over a row of
answers by sum (:func:`_summed`).
Two cells one above the other can instead hold four rows (:func:`_stacked`): the
last two live inputs add to them rather than walk, and a nest of guards counts
them down, writing the answer under the read cell.  An empty cell costs nothing,
as the painting passes it by (n=12 random 1847: 4,619 -> 4,088 chars).
A table that few states answer is one loop over the inputs (:func:`_walked`;
two adjacent ones at n=12: 8,156 -> 115 chars, 2026-12-26).
Up to n=10 a cell holds two rows, as 0, 1, 2 or -1, and a read's guard
mirrors the pointer's row and comes back, an odd count ending on the mirror
and an even one at home (:func:`_mirrored`): up to six inputs pick among
adjacent rows with no counter, the reads beside them, the last's parity adds
to the cell and four guards count it down (48 random tables at n=8: 0.832 of
the size, 2026-12-28).

Size:
    O(T) chars: at most one a row, the walks' T/2 and the decoder's, from n=6.
    n=10 parity: 115 chars, n=10 and: 123 chars, n=10 random 1847: 1,380 chars.

Decisions:
    An indexed row is a cell or half of one, with no subtrees to fold or share.
    Three rows a cell cost as much: eight values average 2 in magnitude.
    Retired for the 12 benchmark tables' bar of 10%: two numbers' bits in step
    saved 4.5% on one table, a constant half as a guard and two tables in turn
    nothing.
"""

from collections.abc import Sequence
from functools import cache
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


def _parity(flag: str, temp: str) -> str:
    """Count a read down, toggling a flag ``flag`` away through a temp ``temp`` on.

    The read is 48 or 49, or 0 or 1: the page's "a user defined value" leaves
    open which, and both readings share the parity that ends in the flag.  The
    flag and the temp start and end at 0; the pointer ends on the flag.
    """
    back = _reverse(flag)
    home = _reverse(temp)
    toggle = f"{temp}+{home}(-{temp}-{home}){temp}(-{home}+{temp}){home}"
    return f"(-{flag}{toggle}{back}){flag}"


def _reverse(moves: str) -> str:
    """Return the moves that undo ``moves``."""
    return moves[::-1].translate(str.maketrans("<>^v", "><v^"))


#: The parity of a read, in the counter below it, by a temp to its right.
_SUB = _parity("v", ">")
#: The parity of a walked read, in the row below it, by a temp above it.
_COUNTED = _parity("v", "^^")
#: The parity of the last read, in the spare column, by a temp above that.
_LAST = _parity(">", "^")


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


def egl(truth_table: str, width: int | None = None) -> str:
    """Build an EGL program computing ``truth_table``; ``width`` wraps it."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _wrap("2,1:" + "x" * n + ">" + "+" * int(bit) + "=", width)
    lookup = input_weights(truth_table, n)
    programs = [
        _looked_up(lookup),
        _stacked(lookup),
        _summed(lookup),
        _walked(truth_table, n),
        _mirrored(lookup),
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
    # A spare column on the right holds each guard's temp.
    home = "%^<<" if len(rows) % 2 and columns > 1 else "_^"
    paint = f"{columns + 1},{3 * len(rows)}:vv{'vvv'.join(rows)}{home}"
    reads = "".join(f"x{_SUB}(-{move})^" if move else "x" for move in moves)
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


#: Inputs past this many, ahead of the last, walk right over columns.
_MIRRORED = 6


@cache
def _mirrors(levels: int) -> tuple[int, int, int, tuple[int, ...]]:
    """Return the height, the reads' row, the first table row and each guard's ``K``.

    Guard ``i`` mirrors the ``2 ** i`` rows reached so far onto the rows just
    below or just above them (the first always below), as ``r -> K - r``: ``_``
    then ``K - height`` rows down.  Of the ``2 ** (levels - 1)`` ways and every
    height near them, the cheapest moves, first row, way home and header win:
    a fixed list, whatever the table.  Rows start at 1 (``_`` fixes row 0) and
    stop below the height.  The first mirror is below, so a counted guard's
    counter row under the reads is always a table row.
    """
    best: tuple[int, int, int, int, tuple[int, ...]] | None = None
    for sides in range(1 << (levels - 1)):
        low = high = 0
        mirrors = []
        for level in range(levels):
            if level == 0 or sides >> (level - 1) & 1:
                mirrors.append(2 * high + 1)
                high += 1 << level
            else:
                mirrors.append(2 * low - 1)
                low -= 1 << level
        for span in range(min(mirrors) - 2, max(mirrors) + 3):
            start = max(1 - low, high + 1 - span)
            height = span + 2 * start
            end = high + start
            back = min(end - start, 1 + abs(start - height + end))
            moves = sum(abs(k - span) for k in mirrors) + low + start + back
            cost = moves + len(str(height))
            if best is None or cost < best[0]:
                ks = tuple(k + 2 * start for k in mirrors)
                best = cost, height, start, low + start, ks
    assert best is not None
    return best[1:]


def _vertical(rows: int) -> str:
    """Move ``rows`` down, or up if negative."""
    return "v" * rows if rows > 0 else "^" * -rows


def _mirrored(lookup: WeightedLookup) -> str | None:
    """Pick a two-row cell's row by mirrors: a read's guard moves its row's parity.

    "The code within the parentheses will continue to be executed until the
    element that the loop was declared on is equal to 0" (the page), so
    ``x(-_t-)`` takes 1 from the read and 1 from its mirror ``K - r`` each
    pass: it ends on the read after an even count and on the mirror after an
    odd one, so 48 and 0 stay and 49 and 1 move, whichever the reading.  ``_``
    takes row ``r`` to ``height - r`` on rows 1 and up, the reading fixed by
    the page's ``10,10:v>>_++#`` grid (the interpreter's Decisions).  The
    table's ``2 ** j`` rows are adjacent (:func:`_mirrors`), the reads in as
    many columns beside them; inputs past ``_MIRRORED``, ahead of the last,
    walk right first with counted guards, each counting its read's parity
    into the row below by a temp above.  A cell holds two rows, as 0, 1, 2 or
    -1: the last input's parity, counted in a spare column, adds to the cell
    and four nested guards count it down.  A cell a row instead was 0.52 of
    the size on the 256 tables at n=3 but equal at n=8 and up and on the 12
    benchmark tables, under the bar (2026-12-31).  None under two live inputs.
    """
    weights, table = lookup
    live = [at for at, weight in enumerate(weights) if weight]
    if len(table) < 4 or len(live) < 2:
        return None
    last, placed = live[-1], live[:-1]
    walked = max(0, len(placed) - _MIRRORED)
    across, mirrored = placed[:walked], placed[walked:]
    columns = 1 << walked
    height, start, first, ks = _mirrors(len(mirrored))
    cells = {}
    for at in range(0, len(table), 2):
        bits = [at // weights[i] & 1 for i in placed]
        column = sum(bit << m for m, bit in enumerate(bits[:walked]))
        row = start
        for k, taken in zip(ks, bits[walked:], strict=True):
            mirror = k - row
            if not (0 < row < height and 0 < mirror < height and mirror != row):
                raise AssertionError(f"a guard of {k} at row {row} has no mirror")
            row = mirror if taken else row
        cells[row, column] = _PAIRS[table[at : at + 2]]
    paint = []
    for row in range(first, first + (1 << len(mirrored))):
        order = range(columns) if (row - first) % 2 == 0 else range(columns)[::-1]
        paint.append(
            (">" if (row - first) % 2 == 0 else "<").join(
                cells[row, column] for column in order
            )
        )
    end = first + len(paint) - 1
    # At every level to _MIRRORED, _mirrors picks a home up the table, never via ``_``.
    home = _vertical(start - end)
    left, right = "<" * columns, ">" * columns
    reads = []
    for at in range(len(weights)):
        if at == last:
            reads.append(f"x{_LAST}(-<{left}+{right}>)<")
        elif at in across:
            reads.append(f"x{_COUNTED}(-{'>' * (1 << across.index(at))})^")
        elif at in mirrored:
            k = ks[mirrored.index(at)]
            reads.append(f"x(-_{_vertical(k - height)}-)")
        else:
            # Past the last, the read's cell is the answer's: clear it.
            reads.append("x(-)" if at > last else "x")
    # The cell holds its value plus the last bit; the read's cell, now 0,
    # prints the answer.
    answer = f"{left}+{right}+{left}(-{right}-{left}(-(-{right}+{left}(-)))){right}="
    return (
        f"{2 * columns + 1},{height}:{'v' * first}{'v'.join(paint)}"
        f"{home}{right}" + "".join(reads) + answer
    )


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
    home = "%<<" if blocks % 2 else "_"
    paint.append(home + "^" * (2 - low))
    # Each guard runs from the counter, a row above the upper cell.
    moves = [
        "v" + "+" * weight + "^" if weight in (1, 2) else _move(weight // 4, columns, 4)
        for weight in weights
    ]
    reads = "".join(f"x{_SUB}(-{move})^" if move else "x" for move in moves)
    answer = f"vvv++(-^+++++v)^{_countdown()}^="
    return f"{columns + 1},{4 * blocks}:{''.join(paint)}{reads}{answer}"


def _summed(lookup: WeightedLookup) -> str | None:
    """Paint a cell a sum of the live inputs, or None without a sum of fewer cells."""
    live = [at for at, weight in enumerate(lookup.weights) if weight]
    if (found := signed_sum(lookup.table, len(live))) is None:
        return None
    moves = [""] * len(lookup.weights)
    for at, weight in zip(live, found.weights, strict=True):
        moves[at] = _move(weight, len(found.outputs))
    return _grid(_units(found.outputs), len(found.outputs), moves, start=-found.low)


#: Read a byte and keep its parity, toggled in the next state's cell by the
#: answer's: 48 or 0 leaves 0 and 49 or 1 leaves 1, whichever the reading.
_PARITY_READ = ",[-<+>>[-<<->>]<<[->>+<<]>]>[-<+>]<"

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
    body = ">>>>" + "+" * n + walk_loop(found, _PARITY_READ) + walk_answer(found) + "."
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
