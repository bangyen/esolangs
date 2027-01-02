"""IRC trench Boolean program generator: a lookup layer 0 sets up for layer 1.

The row starts with the table, one ``0``/``1`` a sum of the inputs' weights.  Layer
0 runs it first, pushing junk that is never popped, then reads each input with
``?#``: a 1 runs ``,`` and resumes layer 1, so the input's weight in ``^`` moves
layer 1's pointer, and ``.`` halts it again.  Layer 1 starts on cell 0, so it stops
on the sum's entry; ``!`` pushes that entry and ``~`` prints it.  An ignored input is
read by a bare ``?`` (:func:`_row`).

The table stays on one row: only ``!`` can turn layer 1, and the page leaves open
which layer runs what ``!`` executes.  Run by layer 0, a turn would deflect layer 0
and ``_`` halt the run, so a fold read only one way (2026-12-27 audit: 128 errors
in 2,368 sampled rows at n=7, notes/reaudit-20261227/result6.md).

One cell can answer both rows of the last input (:func:`_pairs`): ``0`` says 0, ``#``
1, ``1`` the input and a blank its negation.  The cells fill row 0, and layer 0 runs
them first, as pushes and pops, while layer 1 is still halted (the page starts every
upper layer halted); it turns down and left at the right edge and runs the reads and
:data:`_DECODE` right to left on row 1.  ``!`` meets only a blank, ``0``, ``1`` or a
``#`` that pops a 1, and :data:`_DECODE` prints the row's answer.

A table few states answer is walked: layer 0's row is the state, one round an input,
and layer 1 counts the rounds (:func:`_walk`; n=12 two adjacent ones: 154 cells).

``balance=True`` folds the lookup into a square (:func:`_grid`): layer 1 still counts
on row 0, but only to find a column, and layer 0's row carries the rest of the index.

Only the page's stated readings carry the answer: ``!`` meets only a blank, ``0``,
``1``, ``~`` or a ``#`` that pops a 1, which do the same whichever layer runs them.
Every skip is layer 0's.

Size:
    ``2^(k+1) + 4k + n + 1`` chars over ``k`` essential inputs; the pair cells take
    ``2(2^u + 4u + n + 12)`` cells, ``u`` inputs before the last indexing them
    (two more with none).  A constant table is ``n + 2``.  n=4 parity: 31 chars,
    n=10 parity: 73 cells, n=10 random 1847: 1,140 cells.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights, signed_sums
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.token_balance import rendered_side
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program

#: Race :func:`_pairs`, a cell for both rows of the last input.
_PAIRS = True

#: Print the answer of the cell layer 1 is on, running, and read the last input
#: once: a ``0`` cell 0, ``1`` the input, ``#`` 1, a blank its negation.  ``!`` runs
#: only with layer 1 running and never pops below the suffix's own pushes, so the
#: junk under them never matters.  A fixed constant, the shortest found once offline
#: (notes/size-round-24/irc_trench/bfs_hash.py): a breadth-first search over strings
#: of nine commands, run on the eight cases of cell and input at once, each case's
#: state a stack of at most 4 bits, whether the input was read, the output, halted,
#: layer 1 running and a pending skip.  Those states are finitely many, a repeat is
#: dropped and the length is capped at 18, so it always finishes; it found this at 13.
_DECODE = "001!#.?#.##1~"

#: A cell for the row pair (answer with the input 0, with it 1).  Each is harmless
#: when layer 0 runs it first: ``0`` and ``1`` push, ``#`` pops, a blank does nothing.
_CELL = {"00": "0", "01": "1", "11": "#", "10": " "}


def irc_trench(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs read."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "?" * n + bit + "~"
    lookup = input_weights(truth_table, n)
    programs = [
        _row(*lookup),
        *(_row(found.weights, found.outputs) for found in signed_sums(lookup)),
        _walk(truth_table, n),
        _pairs(truth_table, n) if _PAIRS else "",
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


def _pairs(table: str, n: int) -> str:
    """Return two rows: the cells on row 0, layer 0's reads on row 1, right to left.

    Each cell answers a row pair the last input picks between (:data:`_CELL`), and
    the other inputs it depends on index them with weights in powers of two, as in
    :func:`_row`.  Layer 0 runs the cells, turns down and left at the right edge,
    and reads; layer 1 starts halted on the first cell.  A ``#`` last cell may skip
    the next one, so a pad column keeps the turn.  :data:`_DECODE` prints the answer.
    """
    m = n - 1
    cells = [_CELL[table[2 * p : 2 * p + 2]] for p in range(1 << m)]
    bits = [1 << (m - 1 - i) for i in range(m)]
    used = [
        i for i in range(m) if any(c != cells[p ^ bits[i]] for p, c in enumerate(cells))
    ]
    kept = "".join(
        cells[sum(bits[i] for k, i in enumerate(used) if q >> (len(used) - 1 - k) & 1)]
        for q in range(1 << len(used))
    )
    weight = {i: 1 << (len(used) - 1 - k) for k, i in enumerate(used)}
    code = [] if used else [","]
    for i in range(m):
        if i not in weight:
            code.append("?")
            continue
        last = ",0" if i == used[-1] else ".0"
        code.append(f"?#,{'^' * weight[i]}{last}")
    reads = "".join(code) + _DECODE
    width = max(len(kept) + (kept[-1] == "#"), len(reads))
    return kept.ljust(width) + "`\n" + reads[::-1].rjust(width) + "`"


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


def _grid_side(n: int, high: int) -> int:
    """Return the rendered side of :func:`_grid` over ``high`` column inputs."""
    low = n - high
    width = 2 + (1 << high) - 1 + 5 * high + 2 + 3 * low + 4 * (1 << high)
    return rendered_side(width, 1 + 3 * (1 << low))


def _grid(table: str, n: int, high: int) -> str:
    """Return a square lookup: the first ``high`` inputs pick a column, the rest a row.

    Layer 0 turns down at row 0's second cell and spirals onto row 1 heading right,
    so it never runs the cells layer 1 reads.  There the first ``high`` inputs move
    layer 1 by their weights as in :func:`_row`, and ``,^`` resumes it one cell on.
    Each later input's ``?#`` and a turn take a 1 down, and three turns set it
    heading right again ``3 * 2^k`` rows lower, ``k`` inputs after it: a lane every
    third row, the lane the low inputs' value.  On it layer 0 runs groups of ``^!#``
    and a turn: layer 1 steps and ``!`` pushes row 0's cell, a ``0`` until the ``1``
    at column ``2^high + 1``, which turns layer 0 down on the group whose count
    completes the high inputs' value.  Below the turn are the answer and a turn left
    onto ``~_``.  ``!`` meets only ``0`` and ``1``, and every skip is layer 0's.
    """
    low = n - high
    grid: list[dict[int, str]] = [{} for _ in range(1 + 3 * (1 << low))]
    mark = (1 << high) + 1
    grid[0] = {1: "`", **dict.fromkeys(range(2, mark), "0"), mark: "1"}
    grid[1][0] = grid[2][0] = grid[2][1] = "`"
    code = "".join(f"?#,{'^' * (1 << (high - 1 - i))}.0" for i in range(high))
    grid[1] |= dict(enumerate(code + ",^", 2))
    col = 4 + len(code)
    for i in range(low):
        drop = 3 << (low - 1 - i)
        for prefix in range(1 << i):
            row = 1 + 2 * drop * prefix
            grid[row] |= dict(enumerate("?#`", col))
            grid[row + drop][col + 1] = "`"
            grid[row + drop + 1] |= {col + 1: "`", col + 2: "`"}
        col += 3
    for lane in range(1 << low):
        row = 1 + 3 * lane
        for step in range(1 << high):
            at = col + 4 * step
            entry = ((1 << high) - 1 - step) << low | lane
            grid[row] |= dict(enumerate("^!#`", at))
            grid[row + 1][at + 3] = table[entry]
            grid[row + 2] |= dict(enumerate("_~`", at + 1))
    return "\n".join(
        "".join(row.get(at, " ") for at in range(max(row) + 1)) for row in grid
    )


def _balance(table: str) -> str:
    """Return the default program or :func:`_grid`, whichever renders squarer."""
    n = _validate_truth_table(table)
    high = min(range(1, n + 1), key=lambda each: _grid_side(n, each))
    return min(irc_trench(table), _grid(table, n, high), key=balance_score)


def irc_trench_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    if request.balance:
        return _balance(request.table)
    return irc_trench(request.table)
