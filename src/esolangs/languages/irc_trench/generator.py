"""IRC trench Boolean program generator: a lookup layer 0 sets up for layer 1.

The row starts with the table over the essential inputs, one ``0``/``1``
per row.  Layer 0 runs it first, pushing junk that is never popped, then
reads each input with ``?#``: a 1 runs ``,`` and resumes layer 1, so the
input's weight in ``^`` moves layer 1's pointer, and ``.`` halts it again.
Layer 1 starts on cell 0, so it stops on the row's entry; ``!`` pushes that
entry and ``~`` prints it.  An ignored input is read by a bare ``?``.

Where that takes fewer cells, the table folds into rows and layer 0 winds
around it instead, never entering it: layer 1 turns down at (0, 1), walks to
a row, turns right and walks to the entry ([ablations.wound_table]).

Interchangeable inputs share a weight in a second one-line form, so a
symmetric table is its answers by count.

Where the leading inputs leave only two tables, one lookup pushes which, a
loop carries layer 1 to the flag ending that table, and the pushed bit is
popped as the second lookup's first input, which may push a bit in turn
(:func:`_split`): ``f ^ g ^ h`` over thirds is 403 chars at n=12, 695 as two.

A table few states answer also races a walk: layer 0's row is the state, and
each input turns it down to a row that carries it back and up to the next
state's (:func:`_walk`).  Layer 1 is never touched.  n=12 two adjacent
ones: 2,052 cells against 4,422.

Only the page's stated readings carry the answer: ``!`` meets only a turn,
``0`` or ``1``, which do the same whichever layer runs them, and layer 1
is running when it does.  Every skip is layer 0's.

Size:
    On one line ``2^(k+1) + 4k + n + 1`` chars over ``k`` essential inputs;
    folded, ``2^k + O(2^(k/2))`` cells.  A constant table is ``n + 2``.
    n=4 parity: 31 chars, n=10 parity: 1,190 cells; n=12 random xor halves:
    955 cells, against 4,422 as one lookup.
"""

from collections.abc import Sequence
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SplitLookup,
    chained_lookups,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def irc_trench(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the inputs read."""
    n = _validate_truth_table(truth_table)
    lookup = input_weights(truth_table, n)
    weights, table = lookup
    if len(table) == 1:
        # Nothing to look up: read the inputs and print the constant.
        return "?" * n + table + "~"
    row = _row(weights, table)
    fold = smallest_fold(weights)
    cells, program = len(row), row
    if fold is not None and fold.cells < cells:
        cells, program = fold.cells, fold.draw(table)
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 4,487 -> 87 cells.
    for summed in signed_sums(lookup):
        row = _row(summed.weights, summed.outputs)
        if len(row) < cells:
            cells, program = len(row), row
    for chain in chained_lookups(lookup, lambda found: len(found.table)):
        grid = _split(chain)
        size = 2 * grid.index("\n")
        if size < cells:
            cells, program = size, grid
    if (found := machine(truth_table)) is not None:
        grid = _walk(found, n)
        lines = grid.split("\n")
        if len(lines) * max(map(len, lines)) < cells:
            program = grid
    return program


def _walk(found: Machine, n: int) -> str:
    """Return the grid of ``found``, two states or more, a column span an input.

    State ``s`` is read on row ``s`` at even inputs and ``S + s`` at odd ones.
    ``?#`` then turns a 1 down at once and a 0 two cells on, each column the
    edge's own, to the row of its next state ``t``, ``2S + t``.  That row
    runs left, where ``@`` steps over the other edges' turns, to a turn up
    and one right onto the next input's row ``t``, clear of this input's
    reads.  After the last input a column prints: ``~`` on an empty stack
    prints 0, ``1~`` a 1, and the pointer leaves the grid.
    """
    states = len(found.moves[0])
    grid: list[dict[int, str]] = [{} for _ in range(3 * states)]
    col = 0
    reached = {found.start}
    for stage in range(n):
        last = stage == n - 1
        here, there = (0, states) if stage % 2 == 0 else (states, 0)
        ups = col
        if not last:
            col += states
        targets: set[int] = set()
        for state in sorted(reached):
            grid[here + state][col] = "?"
            grid[here + state][col + 1] = "#"
            zero, one = found.moves[0][state], found.moves[1][state]
            # One next state either way needs only the turn both reach.
            edges = [(4, zero)] if zero == one else [(2, one), (4, zero)]
            for offset, to in edges:
                if to is None:
                    continue
                down = col + offset
                grid[here + state][down] = "`"
                if not last:
                    targets.add(to)
                    grid[2 * states + to][down] = "`"
                    grid[2 * states + to][down + 1] = "@"
                    continue
                if found.answers[to]:
                    grid[-2][down] = "1"
                grid[-1][down] = "~"
            col += 5 if last else 6
        for to in targets:
            grid[2 * states + to][ups + to] = "`"
            grid[there + to][ups + to] = "`"
        reached = targets
    width = [max(row, default=-1) + 1 for row in grid]
    return "\n".join(
        "".join(row.get(at, " ") for at in range(end))
        for row, end in zip(grid, width, strict=True)
    )


#: Layer 0's ring between two lookups: it steps layer 1 to a flag, pushes
#: it and goes round again on a 1.  ``0#`` skips the ring's first turn on the
#: way in.
_RING = ("0#`^!#`", "  ` ^ `")


def _split(chain: list[SplitLookup]) -> str:
    """Return two rows: the tables, then each lookup and its ring.

    A table's entry ``i`` is cell ``2i``, ahead of a flag that is 0 on the
    last only, so the ring leaves layer 1 on one cell from any entry; the
    next table starts after it.  The last table has no flags.
    """
    stages = [chain[0].first, *(split.second for split in chain)]
    head = "".join("1".join(found.table) + "0" for found in stages[:-1])
    head += stages[-1].table
    done, weights, under = 0, stages[0].weights, ""
    for at, found in enumerate(stages):
        if at:
            # Layer 1 runs out of the ring: a step onto the next table, then
            # halted.
            under = under.ljust(len(head)) + _RING[1]
            weights = found.weights
        lead = max(i for i, weight in enumerate(weights) if weight) + 1
        scale = 2 if at < len(chain) else 1
        if at:
            head += _RING[0] + "^." + _read("", scale * chain[at - 1].state) + ".0"
        reads = [_read("?", scale * weight) for weight in weights[done:]]
        if at < len(chain):
            del reads[lead - done :]
        last = max(i for i, read in enumerate(reads) if read[1:])
        for i, read in enumerate(reads):
            if read[1:]:
                reads[i] = read + (",0" if i == last else ".0")
        head += "".join(reads) + "!"
        done = lead
    return head + "~\n" + under


def _read(source: str, weight: int) -> str:
    """Move layer 1 ``abs(weight)`` cells on ``source``'s bit, or its NOT.

    The bit is read by ``source``, or is the one already pushed.  A negative
    weight resumes first, and a 1 then halts it.
    """
    if not weight:
        return "?"
    resume = f"{source}#," if weight > 0 else f",{source}#."
    return resume + "^" * abs(weight)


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


def smallest_fold(weights: Sequence[int]) -> "_Fold | None":
    """Return the fold of fewest cells over every count of row inputs."""
    used = len(weights) - weights.count(0)
    folds = [_frame(weights, high) for high in range(1, used)]
    return min(folds, key=lambda fold: fold.cells, default=None)


class _Fold(NamedTuple):
    """A table of ``2^high`` rows, and the code's four sides around it."""

    sides: tuple[str, ...]
    size: tuple[int, int]

    @property
    def cells(self) -> int:
        """The bounding box."""
        return self.size[0] * self.size[1]

    def draw(self, table: str) -> str:
        """Wind the code clockwise from (0, 0), turning at the other corners."""
        height, width = self.size
        top, right, bottom, left = self.sides
        block = len(table) // (height - 2)
        lines = [top + "`"]
        right, left = right.ljust(height - 2), left.ljust(height - 2)[::-1]
        for r in range(height - 2):
            entries = table[r * block : (r + 1) * block]
            lines.append(left[r] + ("`" + entries).ljust(width - 2) + right[r])
        lines.append("`" + bottom.ljust(width - 2)[::-1] + "`")
        return "\n".join(line.rstrip() for line in lines)


def _frame(weights: Sequence[int], high: int) -> _Fold:
    """Fit the code around the table in the narrowest box.

    Layer 1 turns down at (0, 1), which layer 0 skips, walks ``high`` inputs'
    rows down column 1, turns right there by three ``!`` and walks the rest.
    A skip must not pass a corner, so a command and the cell it may skip stay
    on one side.
    """
    used = [w for w in weights if w]
    block = 1 << (len(used) - high)
    codes = [".`", ",", "^", "!", "^", "."]
    seen = 0
    for weight in weights:
        if not weight:
            codes.append("?")
            continue
        seen += 1
        codes.append("?#,")
        codes.append("^" * (weight // block if seen <= high else weight))
        codes.append(",0" if seen == len(used) else ".0")
        if seen == high:
            codes += [",", "!", "!", "!", "^", "."]
    codes += ["!", "~", "_"]
    height = (1 << high) + 2
    length = sum(map(len, codes))
    width = max(block + 3, (length - 2 * height + 8) // 2)
    while (sides := _wind(codes, width, height)) is None:
        width += 1
    return _Fold(sides, (height, width))


def _wind(codes: list[str], width: int, height: int) -> tuple[str, ...] | None:
    """Split the codes over the sides, with a junk push before a corner.

    Only a run of ``^`` goes round one.
    """
    rooms = [width - 1, height - 2, width - 2, height - 2]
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
                sides[side].append("0" * rooms[side])
                side += 1
                if side == 4:
                    return None
    return tuple(map("".join, sides))


def irc_trench_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return irc_trench(request.table)
