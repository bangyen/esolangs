"""Walk a state machine over the inputs, one round of layer 0 an input.

Layer 0's row is the state, ``S`` of them under row 0.  A round pushes the
state's answer, has layer 1 run its own cell and step on (``!^``), and reads:
``?#`` turns a 1 down at once and a 0 a column later.  The next state's row in
the lower half carries it left, where ``@`` steps over the other turns, to a
turn up and one right onto that state's row.

Layer 1 is the counter.  Its cells on row 0 are blank but the last, a ``~``:
that prints the answer just pushed, and the step after it leaves the grid.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine


def walk(found: Machine, n: int) -> str:
    """Return the grid of ``found`` with the fewest cells, two states or more."""
    entries = range(-1, len(found.answers) + 1)
    grids = (_draw(found, n, entry) for entry in entries)
    return min(filter(None, grids), key=cells)


def cells(grid: str) -> int:
    """Return the area of ``grid``'s bounding box."""
    lines = grid.split("\n")
    return len(lines) * max(map(len, lines))


def _draw(found: Machine, n: int, entry: int) -> str | None:
    """Return the grid that layer 0 enters by a column before state ``entry``'s.

    Row 0 moves layer 1 as it takes layer 0 to that column, whose own ``^``
    above row ``entry``, where no state passes, move it further.  Entry -1 is
    the column of the rounds' ``^``.  None if layer 1 cannot get far enough
    for its last cell to be the grid's last column.
    """
    states = len(found.answers)
    grid: list[dict[int, str]] = [{} for _ in range(2 * states + 1)]
    turns: list[list[int]] = [[] for _ in range(states)]
    col, before = states + 4, -2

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

    enter = states + 2
    for state in range(states + 1):
        if state == entry:
            enter = turn(found.start)
        if state == states:
            break
        row = grid[1 + state]
        row[state] = grid[1 + states + state][state] = "`"
        row |= enumerate(f"{int(found.answers[state] or 0)}!^?", states)
        zero, one = found.moves[0][state], found.moves[1][state]
        if zero is not None and one is not None and zero != one:
            row[col] = "#"
            col, before = col + 1, -2
            row[turn(one)] = row[turn(zero)] = "`"
        elif (to := one if zero is None else zero) is not None:
            row[turn(to)] = "`"
    if entry < 0:
        turns[found.start].append(enter)

    width = max(map(max, grid[1:])) + 1
    # Layer 1 clears layer 0's turn on row 0, then steps to its first cell.
    steps = [states] if entry < 0 else range(2, entry + 1)
    ends = [(enter + step + n - 1, step) for step in steps if step > 1]
    if not (ends := [end for end in ends if end[0] >= width - 1]):
        return None
    last, step = min(ends)
    grid[0] = {**dict(enumerate("," + "^" * (enter - 1) + "`")), last: "~"}
    for row in grid[1 : 1 + step]:
        row[enter] = "^"
    for row, cols in zip(grid[1 + states :], turns, strict=True):
        for at in cols:
            row[at] = "`"
            if at != max(cols):
                row[at + 1] = "@"
    return "\n".join(
        "".join(row.get(at, " ") for at in range(max(row) + 1)) for row in grid
    )
