r"""2D-Reverse programs that answer by a sum of their inputs at signed weights.

Every row starts in column 0 and runs east.  Its padding wraps the pointer
onto its own ``\``, south into column 0 of the next row, so no row is
indented.  A ring is two such rows, drawn here for a weight of 2::

    xC    \
    \22+C+x

Entered from the north with memory 1's cell at (0, c), it runs its ``2``
heading west c times and leaves east past the lower ``x``: the cell's
horizontal value counts the laps, so ``x`` tells the way in from the lap.

The program writes the answers by sum into memory 2, counts each run of inputs
of one size of weight on a cell of memory 1, steps pointer 2 west by every
count, a ring a cell, and swaps the answer onto a fresh cell east of the
counts.  There ``x`` tells the answer, each side swaps it back and marks the
cell by a loop, (2, 0) for 0 and (1, 0) for 1, and turns the run back: run
backward, every command undoes itself, so the run returns to ``$`` with both
memories zero but the mark.  West of ``$`` the pointer wraps to the bottom
row, which walks pointer 1 to the mark, negates it and adds 2, and the
generator's run back west takes the answer to (-1, 0).
"""

from collections.abc import Sequence
from itertools import groupby

from esolangs.languages.two_d_reverse.descriptor import TEMPLATE_CHAR


def summed_rows(weights: Sequence[int], answers: str) -> list[str]:
    """Return the rows of the program for ``answers`` by sum, the least first.

    Every ring crosses the grid's width, so the answers fold onto rows no wider
    than the widest ring's.
    """
    # Ignored inputs after the last read one go on its cell, once it is spent.
    last = max(i for i, weight in enumerate(weights) if weight) + 1
    runs = [
        (abs(run[0]), run)
        for run in (list(run) for _, run in groupby(weights[:last], key=abs))
    ]
    # The answers go west from where pointer 2 ends.
    row = "$" + "2".join("+s" if answer == "1" else "" for answer in reversed(answers))
    cells = []
    for column, (size, run) in enumerate(runs):
        if size:
            cells.append((column, size))
        row += _count(run, final=column == len(runs) - 1)
        row += "1" * (column < len(runs) - 1)
    row += "C"
    here, size = cells.pop()
    rows = [*_ring(size)]
    for column, size in reversed(cells):
        # A row west takes pointer 1 back to the cell.
        back = "C" + "1" * (here - column)
        width = max(len(rows[-1]), len(back) + 1)
        rows[-1] = rows[-1].ljust(width) + "\\"
        rows += ["/" + back.ljust(width - 1) + "/", *_ring(size)]
        here = column
    rows[-1] += TEMPLATE_CHAR * (len(weights) - last)
    rows += _cleanup(rows, len(runs) - here, len(runs))
    step = max(map(len, rows)) - 1
    return ["\\" + row[at : at + step] for at in range(0, len(row), step)] + rows


def summed_fresh(weights: Sequence[int]) -> int:
    """The cell pointer 1 halts on: one past the last run's count."""
    last = max(i for i, weight in enumerate(weights) if weight) + 1
    return len(list(groupby(weights[:last], key=abs)))


def _cleanup(rows: list[str], east: int, fresh: int) -> list[str]:
    """End the last row on a fresh cell and draw the loops under it; return the rows.

    ``east`` cells take pointer 1 past the counts to cell ``fresh``, where ``s``
    brings the answer in and a mirror turns south onto ``X``: a 0 goes west, a
    1 east, each through an ``s`` that zeroes the cell again and down onto a
    loop that marks it (2, 0) or (1, 0).  The last row walks to the mark from
    column 0, negates it and adds 2.
    """
    rows[-1] += "1" * east + "s\\"
    e = len(rows[-1]) - 1
    below = [
        " " * (e - 2) + "/sXs\\",
        " " * (e - 3) + "/X \\/X\\",
        " " * (e - 3) + "\\++/\\+/",
    ]
    final = "/" + "1" * fresh + "CC++@"
    if len(final) <= e - 3:
        below[-1] = final + below[-1][len(final) :]
    else:
        below.append(final)
    return below


def _ring(size: int) -> tuple[str, str]:
    bottom = f"\\{'2' * size}+C+x"
    return "xC".ljust(len(bottom) - 1) + "\\", bottom


def _count(run: list[int], *, final: bool) -> str:
    """Count on a cell the ones at positive weights and the zeros at negative ones.

    An input adds 1 to the cell, negated by ``CC`` between two of opposite
    signs, and a ``+`` a negative input, on the cell unnegated, turns its ones
    into zeros.  The cell is left negated if ``final``.
    """
    if not run[0]:
        return TEMPLATE_CHAR * len(run)
    owed = "+" * sum(weight < 0 for weight in run)
    # An empty cell is its own negative.
    up, text = run[0] > 0, ""
    for weight in run:
        if (weight > 0) != up:
            up = not up
            text += "CC"
        if up:
            text += owed
            owed = ""
        text += TEMPLATE_CHAR
    if owed:
        text += "CC" + owed
        up = True
    return text + "CC" * (up == final)
