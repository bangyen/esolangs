"""IRC trench Boolean program generator: a lookup layer 0 sets up for layer 1.

The row starts with the table, one ``0``/``1`` a sum of the inputs' weights.  Layer
0 runs it first, pushing junk that is never popped, then reads each input with
``?#``: a 1 runs ``,`` and resumes layer 1, so the input's weight in ``^`` moves
layer 1's pointer, and ``.`` halts it again.  Layer 1 starts on cell 0, so it stops
on the sum's entry; ``!`` pushes that entry and ``~`` prints it.  An ignored input is
read by a bare ``?`` (:func:`_row`).

Folded into rows, the table has layer 0 wind around it instead, never entering it:
layer 1 turns down at (0, 1), walks to a row, turns right and walks to a cell of two
entries (:func:`_fold`, [ablations.two_rows_a_cell_20261225]).

A table few states answer is walked: layer 0's row is the state, one round an input,
and layer 1 counts the rounds (:func:`_walk`; n=12 two adjacent ones: 154 cells).

Only the page's stated readings carry the answer: ``!`` meets only a blank, a turn,
``0``, ``1`` or ``~``, which do the same whichever layer runs them, or ``_``, which
halts layer 1, and layer 1 is running when it does.  Every skip is layer 0's.

Size:
    On one line ``2^(k+1) + 4k + n + 1`` chars over ``k`` essential inputs; folded,
    ``2^(k-1) + O(2^(k/2))`` cells.  A constant table is ``n + 2``.  n=4 parity: 31
    chars, n=10 parity: 73 cells, n=10 random 1847: 792 cells.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights, signed_sums
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def irc_trench(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs read."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "?" * n + bit + "~"
    lookup = input_weights(truth_table, n)
    programs = [
        _row(*lookup),
        *(_row(found.weights, found.outputs) for found in signed_sums(lookup)),
        _fold(*lookup),
        _walk(truth_table, n),
    ]
    return min((each for each in programs if each), key=grid_rank)


def _row(weights: Sequence[int], table: str) -> str:
    """Return the one-line program: the table, then a read an input."""
    last = max(i for i, w in enumerate(weights) if w)
    parts = [table]
    for i, weight in enumerate(weights):
        if not weight:
            parts.append("?")
            continue
        # ``.0`` halts layer 1 and pushes junk, or, if a 0 left it halted,
        # skips the ``0``.  After the last input ``,0`` resumes it instead,
        # or skips the ``0`` if a 1 left it running, so ``!`` reads it live.
        # A negative weight resumes first, and a 1 then halts it.
        read = "?#," if weight > 0 else ",?#."
        parts.append(f"{read}{'^' * abs(weight)}{',0' if i == last else '.0'}")
    parts.append("!~")
    return "".join(parts)


#: What a cell run by layer 1 leaves of the two answers its row's last input picks
#: from.  :func:`_fold` has pushed ``01``, and another ``0`` on a 1: a blank leaves
#: the last, and ``_`` halts layer 1, on which layer 0 pops one.
_PAIRS = {"00": "0", "11": "1", "10": " ", "01": "_"}


def _fold(weights: Sequence[int], table: str) -> str | None:
    """Wind the code around the table in the narrowest box, or None under 3 inputs.

    A cell holds the two rows of the last read input (:data:`_PAIRS`).

    Layer 1 turns down at (0, 1), which layer 0 skips, walks the first ``high`` read
    inputs' rows down column 1, turns right there by three ``!`` and walks the rest.
    """
    used = [i for i, w in enumerate(weights) if w]
    if len(used) < 3:
        return None
    *walked, last = used
    high = max(1, (len(walked) - 1) // 2)
    block = 1 << (len(walked) - high)
    codes = [".`", ",", "^", "!", "^", "."]
    for i in range(last):
        if i not in walked:
            codes.append("?")
            continue
        weight = weights[i] // 2
        codes.append("?#,")
        codes.append("^" * (weight if i > walked[high - 1] else weight // block))
        codes.append(",0" if i == walked[-1] else ".0")
        if i == walked[high - 1]:
            codes += [",", "!", "!", "!", "^", "."]
    # A blank is there for a popped 0 to skip.
    ignored = ["?# "] * (len(weights) - last - 1)
    codes += ["0", "1", "?#0", "!", ",# ", *ignored, "~", "_"]
    cells = [_PAIRS[table[at : at + 2]] for at in range(0, len(table), 2)]
    rows = 1 << high
    width = block + 3
    while (sides := _wind(codes, width, rows)) is None:
        width += 1
    top, right, bottom, left = sides
    lines = [top + "`"]
    right, left = right.ljust(rows), left.ljust(rows)[::-1]
    for r in range(rows):
        entries = "".join(cells[r * block : (r + 1) * block])
        lines.append(left[r] + ("`" + entries).ljust(width - 2) + right[r])
    lines.append("`" + bottom.ljust(width - 2)[::-1] + "`")
    return "\n".join(line.rstrip() for line in lines)


def _wind(codes: list[str], width: int, rows: int) -> tuple[str, ...] | None:
    """Split the codes clockwise over the box's sides, or None if they do not fit.

    A skip must not pass a corner, so a command and the cell it may skip stay on one
    side, with blanks before the corner.  Only a run of ``^`` goes round one.
    """
    rooms = [width - 1, rows, width - 2, rows]
    sides: list[list[str]] = [[], [], [], []]
    side = 0
    for code in codes:
        size, run = len(code), code[0] == "^"
        while size:
            take = min((size, rooms[side])) if run else size * (size <= rooms[side])
            sides[side].append(code[:take])
            rooms[side] -= take
            size -= take
            if size:
                sides[side].append(" " * rooms[side])
                side += 1
                if side == 4:
                    return None
    return tuple(map("".join, sides))


def _walk(table: str, n: int) -> str | None:
    """Walk a state machine of two states or more, one round of layer 0 an input.

    Layer 0's row is the state, ``S`` of them under row 0.  A round pushes the state's
    answer, has layer 1 run its own cell and step on (``!^``), and reads: ``?#`` turns
    a 1 down at once and a 0 a column later.  The next state's row in the lower half
    carries it left, where ``@`` steps over the other turns, to a turn up and one
    right onto that state's row.

    Layer 1 is the counter.  Its cells on row 0 are blank but the last, a ``~``: that
    prints the answer just pushed, and the step after it leaves the grid.
    """
    if (found := machine(table)) is None:
        return None
    states = len(found.answers)
    grid: list[dict[int, str]] = [{} for _ in range(2 * states + 1)]
    turns: list[list[int]] = [[] for _ in range(states)]
    col, before = states + 5, -2

    def turn(to: int) -> int:
        """Take a column for a turn down to state ``to``'s lower row.

        The turn before leaves an ``@`` in this column on its own row: it would
        take the place of a turn there, and skip one on the row below.
        """
        nonlocal col, before
        col += to - before in (0, 1)
        turns[to].append(col)
        col, before = col + 1, to
        return col - 1

    # Layer 0 comes down this column once; the states' rows skip it by an ``@``.
    enter = turn(found.start)
    for state in range(states):
        row = grid[1 + state]
        row[state] = grid[1 + states + state][state] = "`"
        row |= enumerate(f"{int(found.answers[state] or 0)}!^?@", states)
        row[col] = "#"
        col, before = col + 1, -2
        # A move no input takes goes to state 0.
        row[turn(found.moves[1][state] or 0)] = "`"
        row[turn(found.moves[0][state] or 0)] = "`"
    # Row 0 takes both layers here.  Its two ``^`` below clear layer 0's turn and
    # step layer 1 to its first cell.
    grid[0] = {**dict(enumerate("," + "^" * (enter - 1) + "`")), enter + n + 1: "~"}
    grid[1][enter] = grid[2][enter] = "^"
    for row, cols in zip(grid[1 + states :], turns, strict=True):
        for at in cols:
            row[at] = "`"
            if at != max(cols):
                row[at + 1] = "@"
    return "\n".join(
        "".join(row.get(at, " ") for at in range(max(row) + 1)) for row in grid
    )


def irc_trench_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return irc_trench(request.table)
