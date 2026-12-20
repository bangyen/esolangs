"""Source terms for default pair-tree execution, and the raced size route."""

from esolangs.generation.grid import grid_area
from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import input_weights
from esolangs.languages.back.generator import (
    _FOLD_BASE,
    _back_htree,
    _back_ordered,
    back,
)


def _constant(n: int, program: str) -> bool:
    """Whether ``program`` is the compact constant build.

    The complete compact template distinguishes it from mirrored nonconstant
    and width layouts; a first-character test confuses their loader primers.
    """
    return program == "$-" * n + ">" * n + ("-*" if program.endswith("-*") else "*")


def _chunked(n: int, lines: list[str]) -> bool:
    """Whether ``lines`` draw the chunk route: only its mux walks n+1 cells right."""
    return any(">" * (n + 1) in line for line in lines)


def layout_terms(n: int, program: str) -> dict[str, int]:
    """C and B identify the compact constant; K caps a chunk route's steps.

    K is 0 for any other layout.  The chunk route's beam never climbs (see
    :func:`packed_terms`) and moves west only on the loader's return row
    and the bus rows, so it runs 2L + 2 cells over the loader's two rows
    (L its length), at most W - 1 east through the top tree to the bus
    column, at most W + 3 west back along the bus rows, at most W east
    through the mux, and at most H - 1 south: 2L + 3W + H + 3 for W the
    longest row and H the rows.  Within 15 of the measured worst at
    n=3..12.
    """
    lines = program.split("\n")
    k = 0
    if _chunked(n, lines):
        width, height = max(map(len, lines)), len(lines)
        k = 2 * lines[0].index("\\") + 3 * width + height + 3
    return {
        "C": int(_constant(n, program)),
        "B": int(program.endswith("-*")),
        "K": k,
    }


def execution_terms(_: int, program: str) -> dict[str, int]:
    """E: the steps of the longest run, the halting ``*`` among them."""
    return {"E": _longest_run(program.split("\n"))}


def _longest_run(lines: list[str]) -> int:
    """Walk every path, forking on an unread bit and on an uneven input.

    ``$`` fills as ``-`` or ``+``.  On a 1 both run straight on and leave
    the cell a free bit (None); on a 0 the ``+`` skips a cell, so each fill
    gets its own path.  Cells are never copied, so no path is infeasible.
    """
    width = max(map(len, lines))
    grid = [line.ljust(width) for line in lines]
    longest = 0
    paths: list[tuple[str, int, int, int, int, int, dict[int, int | None], int]]
    paths = [("", 0, 0, 0, 1, 0, {}, 0)]
    while paths:
        # ``fill`` is the pending character of a forked ``$``.
        fill, row, col, a, b, cell, tape, steps = paths.pop()
        while (char := fill or grid[row][col]) != "*":
            value = tape.get(cell, 0)
            fill = ""
            if value is None and char in "$+":
                paths.append((char, row, col, a, b, cell, {**tape, cell: 0}, steps))
                tape[cell] = value = 1
            if char == "$" and not value:
                paths.append(("+", row, col, a, b, cell, dict(tape), steps))
                char = "-"
            if char == "\\":
                a, b = b, a
            elif char == "/":
                a, b = -b, -a
            elif char == "<":
                cell -= 1
            elif char == ">":
                cell += 1
            elif char == "$":
                tape[cell] = None
            elif char == "-" and value is not None:
                tape[cell] = 1 - value
            elif char == "+" and not value:
                row, col = row + a, col + b
            row, col = (row + a) % len(grid), (col + b) % width
            steps += 1
        longest = max(longest, steps + 1)
    return longest


def packed_terms(n: int, program: str) -> dict[str, int]:
    """P: a workspace ceiling for the chunk route, or 0 for any other layout.

    Only the chunk route moves left of cell 0, so only it walks n+1 cells
    right at once (from chunk cell -1-k back to answer cell n).  Its mux
    holds the only ``*``, two per chunk bit.  Each component is capped by
    its range: row and column by the grid, the column direction by two
    bits, the row direction by one (every ``/`` is entered moving west or
    south and every backslash moving east or south, so the beam never climbs),
    the tape's n+1 cells plus 2^m chunk cells and one zero by a bit each,
    the pointer by that length, and the halt and dump flags by one bit
    each.  Every component peaks on some row: random tables at n=10..12
    attain it.
    """
    lines = program.split("\n")
    if not _chunked(n, lines):
        return {"P": 0}
    tape = n + 2 + program.count("*") // 2
    height, width = len(lines), max(map(len, lines))
    return {
        "P": sum(max(1, x.bit_length()) for x in (height - 1, width - 1, tape - 1))
        + tape
        + 5
    }


def route_sizes(table: str) -> dict[str, int]:
    """Area of the route setting the size bound: the comb through n=7, then the fold.

    The default races both, so neither is below the shipped area; a table
    reduced past the fold's base, or constant, gives the shipped program.
    """
    n = len(table).bit_length() - 1
    weights, kept = input_weights(table, n)
    levels = len(kept).bit_length() - 1
    if len(kept) == 1 or (n > 7 and levels <= _FOLD_BASE):
        return {"pinned": grid_area(back(table))}
    ids = subtree_ids(kept)
    if n > 7:
        return {"pinned": grid_area(_back_htree(kept, weights, ids=ids).source)}
    order = tuple(range(levels))
    if symmetric_outputs(kept, levels) is not None:
        order = order[::-1]
    return {
        "pinned": grid_area(_back_ordered(kept, order, None, weights, ids=ids).source)
    }
