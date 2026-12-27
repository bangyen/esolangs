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

One cell can answer both rows of the last input (:func:`_pairs`): a blank says 0, ``~``
1, ``1`` the input and ``0`` its negation.  Layer 0 turns under the first two columns
onto row 1, so it never runs the cells; ``!`` meets only a blank, ``0``, ``1`` or
``~``, and :data:`_DECODE` prints the row's answer.

A table few states answer is walked: layer 0's row is the state, one round an input,
and layer 1 counts the rounds (:func:`_walk`; n=12 two adjacent ones: 154 cells).

Only the page's stated readings carry the answer: ``!`` meets only a blank, ``0``,
``1`` or ``~``, which do the same whichever layer runs them.  Every skip is
layer 0's.

Size:
    ``2^(k+1) + 4k + n + 1`` chars over ``k`` essential inputs; the pair cells take
    ``3(2^u + 4u + n + 16)`` cells, ``u`` inputs before the last indexing them.  A
    constant table is ``n + 2``.  n=4 parity: 31 chars, n=10 parity: 73 cells, n=10
    random 1847: 1,722 cells.
"""

from collections.abc import Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights, signed_sums
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Race :func:`_pairs`, a cell for both rows of the last input.
_PAIRS = True

#: Print the answer of the cell layer 1 is on, running.  After ``011!`` a ``~`` cell
#: has printed 1, and its ``##`` pops 1 then 0, skipping ``,``: layer 1 stays halted,
#: so the later ``,`` resumes it and ``_`` halts layer 0.  Every other cell resumes
#: layer 1 and leaves 0 0 under the input, or 0 1 for a ``0`` cell, whose first ``#``
#: popped its own 0; ``#`` then runs the cell again only if the input is 1, and ``~``
#: prints: 0 for a blank, the input for ``1``, its negation for ``0``.  The input is
#: read once in every case.  The shortest such suffix, found once by a breadth-first
#: search over the eight cases of cell and input
#: (notes/size-round-13/irc_trench/suffix_bfs_tilde.py).
_DECODE = "011!#.#,0?,_#!~"

#: A cell for the row pair (answer with the input 0, with it 1).
_CELL = {"00": " ", "11": "~", "01": "1", "10": "0"}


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
    """Return three rows: the cells on row 0, layer 0's reads on row 1.

    Each cell answers a row pair the last input picks between (:data:`_CELL`), and
    the other inputs it depends on index them with weights in powers of two, as in
    :func:`_row`.  Layer 0 starts on ``,``, resuming layer 1, and turns down, left,
    up and right onto row 1; the ``^`` it passes twice puts layer 1 on the first
    cell.  :data:`_DECODE` prints the answer, and layer 0 halts or leaves the grid.
    """
    m = n - 1
    cells = [_CELL[table[2 * p : 2 * p + 2]] for p in range(1 << m)]
    bits = [1 << (m - 1 - i) for i in range(m)]
    used = [
        i for i in range(m) if any(c != cells[p ^ bits[i]] for p, c in enumerate(cells))
    ]
    kept = [
        cells[sum(bits[i] for k, i in enumerate(used) if q >> (len(used) - 1 - k) & 1)]
        for q in range(1 << len(used))
    ]
    weight = {i: 1 << (len(used) - 1 - k) for k, i in enumerate(used)}
    code = ["."] if used else []
    for i in range(m):
        if i not in weight:
            code.append("?")
            continue
        last = ",0" if i == used[-1] else ".0"
        code.append(f"?#,{'^' * weight[i]}{last}")
    rows = [",`" + "".join(kept), "`^" + "".join(code) + _DECODE, "``"]
    width = max(map(len, rows))
    return "\n".join(row.ljust(width) for row in rows)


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
