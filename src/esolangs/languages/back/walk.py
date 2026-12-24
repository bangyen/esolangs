r"""Walk a state machine in the grid: a state is two or three rows, the tape the inputs.

Every beam between states runs on a 0, so ``+`` before a mirror skips it.  A state's
first row runs east: ``>`` to the next mark, and ``+\`` turns a 1 down; past the last
input the fresh 0 there runs on and is the answer.  Its second row runs on east:
``>`` to the input, and ``+\`` turns a 1 down to the third row, which clears it and
runs west; a 0 goes round the edge.  Either meets the column of its next state.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import product
from math import isqrt

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.generation.template import InputSlot, TemplateToken

type _Cell = tuple[int, int]
type _Grid = dict[_Cell, str]
#: The row it starts in, 1 for east or -1 for west, and the state it goes to.
type _Beam = tuple[int, int, int]

#: The states' parts right of the columns.
_PART = 6
#: States a walk may have: 60 take 0.4 s a drawing, for the area of a 10-input tree.
#: Machines of up to ``_FEW`` try every numbering.
_STATES = 40
_FEW = 12


def grid_walks(
    table: str, n: int, slot: InputSlot, area: int
) -> Iterator[list[dict[int, TemplateToken]]]:
    """Yield walks of ``table`` as sparse rows, the inputs in each order.

    They are the named ones and the two that pair the inputs' ends.  A walk that
    cannot be smaller than ``area`` is not drawn.
    """
    # No drawing of s states took less than 1.08 s^2 cells (234 machines).
    states = min(_STATES, isqrt(area))
    used = essential_inputs(table, n)
    if not used:
        return
    orders = (*named_orders(used), *_paired_ends(used))
    for order in dict.fromkeys(map(tuple, orders)):
        found = machine(read_at(table, list(order), n), states)
        if found is None:
            continue
        load = _load(order, n, slot)
        # Past a few states the numberings by age are within 7% of the best.
        forms = [*numberings(found)][:: 1 if len(found.answers) <= _FEW else 4]
        for form in dict.fromkeys(map(_first, forms)):
            grid, wide, height = _states(form)
            yield min(
                (_drawn(grid, wide + more, height, load, wide) for more in range(9)),
                key=lambda rows: len(rows) * (1 + max(rows[0])),
            )


def _paired_ends(inputs: Sequence[int]) -> Iterator[list[int]]:
    """Yield ``inputs`` with the first beside the last, from outside in and back.

    A diagram of what mirrored inputs make in pairs keeps a constant width.
    """
    pairs = zip(inputs, reversed(inputs), strict=True)
    ends = [*dict.fromkeys(i for pair in pairs for i in pair)]
    yield from (ends, ends[::-1])


def _first(found: Machine) -> Machine:
    """Number the start 0, the others in turn, and fill a move never made."""
    start = found.start
    order = [start, *(s for s in range(len(found.answers)) if s != start)]
    code = {state: at for at, state in enumerate(order)}
    zeros, ones = found.moves
    moves = [
        (
            zeros[s] if zeros[s] is not None else ones[s],
            ones[s] if ones[s] is not None else zeros[s],
        )
        for s in order
    ]
    return Machine(
        (
            tuple(code[zero or 0] for zero, _ in moves),
            tuple(code[one or 0] for _, one in moves),
        ),
        tuple(found.answers[s] for s in order),
        0,
    )


def _load(order: Sequence[int], n: int, slot: InputSlot) -> list[TemplateToken]:
    """Write each input right of a 1, and end left of the first in ``order``."""
    cells = {at: 2 * place + 1 for place, at in enumerate(order)}
    code: list[TemplateToken] = []
    at = cells[min(cells)]
    for place in range(n):
        to = next((cells[later] for later in range(place, n) if later in cells), -1)
        code += ">" * (to - at) + "<" * (at - to)
        code += ["-", slot]
        code += "<-" if place in cells else "+-"
        at = to - (place in cells)
    return [*code, *"<" * (at + 1)]


def _states(found: Machine) -> tuple[_Grid, int, int]:
    """Draw the states and the columns between them, to the columns' left.

    Returns the grid, the columns' width and the height.  A state has a column for
    the beams from above and one for those from below, each the first where every
    beam laid so far still ends in its state's row.
    """
    tops: list[int] = []
    beams: list[_Beam] = []
    height = 0
    moves = [(zero or 0, one or 0) for zero, one in zip(*found.moves, strict=True)]
    for zero, one in moves:
        tops.append(height)
        beams.append((height + 1, 1, zero))
        if zero != one:
            beams.append((height + 2, -1, one))
        height += 2 + (zero != one)
    limit = 4 * len(tops) + 8
    grid: _Grid = {}
    # The load's beam comes in on the first row.
    start = (0, 1, 0)
    routes = {start: {(0, column) for column in range(limit)}}
    for state, top in enumerate(tops):
        for step in (1, -1):
            joins = [b for b in beams if b[2] == state and (b[0] < top) == (step == 1)]
            if not joins:
                continue
            joins.sort(key=lambda beam: step * beam[0])
            for column, guard in product(range(limit), (False, True)):
                marks = {(top, column): "\\/"[step < 0]}
                if guard:
                    marks[top, column - 1] = "+"
                for at, (row, heading, _) in enumerate(joins):
                    marks[row, column] = "\\/"[heading != step]
                    if at:
                        marks[row - step, column] = "+"
                if (guard and not column) or marks.keys() & grid.keys():
                    continue
                moved = [b for b, cells in routes.items() if cells & marks.keys()]
                grid.update(marks)
                paths = {}
                for beam in joins + moved:
                    paths[beam] = _path(grid, beam, tops[beam[2]], limit)
                    if not paths[beam]:
                        break
                else:
                    routes.update(paths)
                    break
                for cell in marks:
                    del grid[cell]
            else:
                raise AssertionError(found)
    wide = 1 + max((column for _, column in grid), default=0)
    # No beam may skip the first cell of a state.
    wide += any((top, wide - 1) in grid and grid[top, wide - 1] == "+" for top in tops)
    for state, top in enumerate(tops):
        zero, one = moves[state]
        part = [">+\\" + "-" * bool(found.answers[state]) + "*"]
        part += ["  \\>+-"] if zero == one else ["  \\>+\\", "    -/"]
        for down, text in enumerate(part):
            for right, char in enumerate(text):
                if char != " ":
                    grid[top + down, wide + right] = char
    grid[0, wide + _PART - 1] = "\\"
    return grid, wide, height


def _path(grid: _Grid, beam: _Beam, goal: int, limit: int) -> set[_Cell]:
    """Return the cells of a beam on a 0 that leaves right on row ``goal``, or none."""
    row, right, _ = beam
    column, down = 0 if right == 1 else limit - 1, 0
    cells = set()
    bottom = max(row for row, _ in grid)
    while 0 <= column < limit and 0 <= row <= bottom:
        if (row, column, down) in cells:
            return set()
        cells.add((row, column, down))
        char = grid.get((row, column))
        if char == "\\":
            down, right = right, down
        elif char == "/":
            down, right = -right, -down
        elif char == "+":
            row, column = row + down, column + right
        row, column = row + down, column + right
    if column < limit or row != goal:
        return set()
    return {(row, column) for row, column, _ in cells}


def _drawn(
    grid: _Grid,
    wide: int,
    height: int,
    load: list[TemplateToken],
    columns: int,
) -> list[dict[int, TemplateToken]]:
    """Lay the load over the states, a row's end going on at the next one's start."""
    span = wide + _PART
    cells: list[TemplateToken] = []
    for token in load:
        # A skip must not pass the row's last cell.
        if token == "+" and len(cells) % (span - 1) == span - 2:
            cells.append(" ")
        cells.append(token)
    rows: list[dict[int, TemplateToken]] = []
    for start in range(0, len(cells), span - 1):
        line = enumerate(cells[start : start + span - 1])
        rows.append({at: token for at, token in line if token != " "})
        rows[-1][span - 1] = "\\"
    first = len(rows)
    rows += [{} for _ in range(height)]
    for (at, column), char in grid.items():
        rows[first + at][column + (wide - columns) * (column >= columns)] = char
    return rows
