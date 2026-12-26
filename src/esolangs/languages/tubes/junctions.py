"""The table drawn as a block of junctions, two rows of it a cell.

Memory columns 0 to 2 start at 2 in memory row 0.  Going up the margin, a high
input's 0 moves the memory pointer up its weight and lays a 1 a step in column 1;
its 1 goes round, so ``k`` counted from the bottom row stays below ``k`` 1s.
Going left under the block, a low input's 1 moves the pointer left its weight.

Code row 0 of the block walks both pointers right until memory is not 0, which
is column 1, and turns down the code column the low inputs chose.  Each junction
there passes a 1 down and turns aside on the 2, in the code row the high inputs
chose.  The side it leaves by is one answer; whether that exit is double, moving
the memory pointer off column 1, is the other.

Every second column is a lane: ``┼`` sends a 2 up, where a lane right of a 1's
answer adds one, so the line above goes right on a 2 and left on a 3.  Both ends
step to memory row -1, which holds a 1 in column 1 alone, and read the last
input: a 0 prints the end's own answer, a 1 the cell there.
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.projection import WeightedLookup

#: By the last input's two answers: whether the exit is on the right, and the 1's.
_JUNCTION = {(1, 1): "╟", (1, 0): "╠", (0, 1): "╫", (0, 0): "╬"}


def junctions(lookup: WeightedLookup, rows: int) -> str | None:
    """Draw ``lookup`` with ``rows`` rows of junctions; None if it cannot.

    The rows are a power of two, at least 4.
    """
    live = [i for i, weight in enumerate(lookup.weights) if weight]
    pairs = len(lookup.table) // 2
    cols = pairs // rows
    # The reads of the ignored inputs before each other one, and after the last.
    ends = [-1, *live, len(lookup.weights)]
    reads = ["◇" * (b - a) for a, b in pairwise(ends)]
    tail = reads.pop()[1:]
    if cols < 5 + 2 * len(tail):
        return None
    weights = [rows >> i for i in range(1, rows.bit_length())]
    split = 1
    # From 32 rows the first of the margin's two columns has room for the 1.
    if rows > 16:
        weights.insert(1, weights.pop())
        split = 2
    canvas: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str, dx: int = 1, dy: int = 0) -> None:
        for i, char in enumerate(text):
            canvas[x + i * dx, y + i * dy] = char

    # The block, its lanes at even columns and the line above them.
    last = 2 * cols
    put(0, -2, "┬─" * cols + "╫")
    put(0, -1, "│ ◉ " * (cols // 2) + "│")
    put(0, 0, "╪╥" * cols + "╪")
    for row in range(rows):
        high = int("".join(str(int(row & weight > 0)) for weight in weights), 2)
        cells = "┼"
        for col in reversed(range(cols)):
            at = 2 * (high * cols + col)
            zero, one = map(int, lookup.table[at : at + 2])
            cells += _JUNCTION[int(col % 2 == zero), one] + "┼"
        put(0, row + 1, cells)
    # Either end reads the last input and prints.
    put(-1, -2, "╙")
    read = "─" * len(tail) + "◇┴"
    put(-1, -3, "╔" + read + "◉◆" + tail + "▷")
    put(len(tail) + 1, -4, "╗◆" + tail + "▷", -1)
    put(last, -3, "╗" + read + "◆" + tail + "▷", -1)
    put(last - 2 - len(tail), -4, "╔◆" + tail + "▷")
    # The margin: two columns of high inputs, each read, then climbed or not.
    climbs = [
        read + "╢◉" + "║◉" * (weight - 1) + "┤"
        for weight, read in zip(weights, reads, strict=False)
    ]
    detours = [
        " " * len(read) + "└◉" + "│" * (2 * weight - 2) + "┌"
        for weight, read in zip(weights, reads, strict=False)
    ]
    sides = [
        ("".join(climbs[part]), "".join(detours[part]))
        for part in (slice(split), slice(split, None))
    ]
    bottom = max(rows + 2, *(len(side[0]) - 3 for side in sides))
    right = last + 7
    put(right, -5, "┐◉◉═◉◉═◉◉▶", -1)
    put(right, -4, "│" * (bottom + 4) + "╛", 0, 1)
    for x, turn, (line, detour) in zip(
        (right - 1, right - 4), "╙└", sides, strict=True
    ):
        put(x, bottom, turn + line.ljust(bottom + 3, "│") + "┐", 0, -1)
        put(x - 1, bottom - 1, detour, 0, -1)
        put(x - 1, -4, "─┌", -1)
        put(x - 2, -3, "│" * (bottom + 3) + ("┘" if turn == "╙" else "╛"), 0, 1)
    # The low inputs, right to left under the block.
    line = "═"
    detour = " "
    for i, read in enumerate(reads[len(weights) : -1], 2):
        weight = cols >> (i - 1)
        line += read + "╧" + "═" * (weight - 1) + "┴"
        detour += " " * len(read) + "┐" + "─" * (weight - 1) + "┌"
    line += reads[-1][1:]
    if len(line) > right - 6:
        return None
    put(right - 7, bottom, line.ljust(right - 6, "─") + "└", -1)
    put(right - 7, bottom - 1, detour, -1)
    put(-1, bottom - 1, "│" * (bottom - 1) + "╒", 0, -1)
    return "\n".join(
        "".join(canvas.get((x, y), " ") for x in range(-1, right + 1)).rstrip()
        for y in range(-5, bottom + 1)
    )
