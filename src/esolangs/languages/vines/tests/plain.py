"""The simplest Vines generator: a column writes the table, a reader takes a cell.

``b`` steps the writer a cell a row and ``@`` writes ``F`` at each 1.  The
inputs of a hex digit stand side by side: leaves shift each seed to its bit, and
merges fold them into one vine that stores it.  The reader waits until every
digit is stored, reads them in turn, each into the pointer of the vine that takes
the cell, and three leaves shift its ``F`` to 1; a ``0`` vine left of it then
writes 0 over the digits.
"""

from itertools import accumulate

#: A digit of one to four inputs, drawn bottom row first; its vine leaves the
#: last row at the column named.
DIGITS = {
    1: (1, [" $", " |>", " |>", " |>", " |"]),
    2: (2, [" $ $", " |>|>", " |>|>", " |>|>", " |<|", " /\\", "  o"]),
    3: (
        4,
        [
            " $ $ $",
            "<| |>|>",
            "<| |>|>",
            "<| |>|>",
            " |>|<|",
            " /\\  |",
            "  / \\",
            "   o|",
            "    o",
        ],
    ),
    4: (
        4,
        [
            " $ $ $ $",
            "<|<| |>|>",
            "<|<| |>|>",
            "<|<| |>|>",
            " |>| |<|",
            " /\\  /\\",
            "  /  \\",
            "   oo",
            "    o",
        ],
    ),
}
#: The bits of a digit from its first input to its last.
BITS = (2, 3, 0, 1)


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    # The high digit first, of the one to four inputs the others leave.
    digits = [(n - 1) % 4 + 1] + [4] * ((n - 1) // 4)
    weights = [
        4 * (len(digits) - 1 - at) + bit
        for at, inputs in enumerate(digits)
        for bit in BITS
        if bit < inputs
    ]
    cells = [""] * len(table)
    for row, answer in enumerate(table):
        cells[sum((row >> n - 1 - i & 1) << w for i, w in enumerate(weights))] = answer
    grid = {}

    def draw(row: int, col: int, text: str) -> None:
        grid.update({(row, col + at): c for at, c in enumerate(text) if c != " "})

    # The last digit is in cell 0, the table from cell 1.
    writer = "".join("b" + "@" * int(answer) for answer in cells).rstrip("b")
    # Stems size the memory: two cells a byte, the answer's last, then up from it
    # the other digits.
    size = f"{(len(table) + len(digits) + 2) // 2:X}"
    reader = 3 + 2 * len(size)
    draw(0, 4, " ".join(size))
    draw(1, 3, " ".join("\\" * len(size)))
    starts = accumulate(digits, lambda at, inputs: at + 2 * inputs + 1, initial=0)
    first = written = 0
    for left, start, m in zip(
        reversed(range(len(digits))), starts, digits, strict=False
    ):
        # One input alone has no row for the leaves of a digit's middle bits.
        leaves, rows = DIGITS[m][0], DIGITS[m][1][: 4 if n == 1 else None]
        for row, text in enumerate(rows):
            draw(row, reader + 3 + start, text)
        # A cell of its own for each digit, below the answer's but the last's.
        to = left + (left > 0)
        first = first or to
        for row, char in enumerate("d" * to + "@", len(rows)):
            draw(row, reader + 3 + start + leaves, char)
        written = max(written, len(rows) + to)
    # The feeder reads the digits, and the pointer beside it takes each.
    feeder = "d" * first + "*"
    pointer = "|" * len(feeder)
    for left in reversed(range(1, len(digits))):
        step = "bb*" if left == 1 else "b*"
        feeder += step
        pointer += "^" + "|" * (len(step) - 1)
    for row, char in enumerate("F" + writer):
        draw(row, 0, char)
    # The reader climbs past the last digit stored before its first read.
    wait = "|" * max(0, written - first)
    pointer, feeder = "0" + wait + pointer + "^b*qd@", "0" + wait + feeder
    for col, spine in ((reader + 1, pointer), (reader + 2, feeder)):
        for row, char in enumerate(spine):
            draw(row, col, char)
    for row in range(len(pointer) - 4, len(pointer) - 1):
        draw(row, reader + 2, ">")
    # Past the feeder's last read, 0 over the digits: cell 0, then below the answer.
    clear = "@" + "dd@" * (len(digits) > 1) + "d@" * (len(digits) - 2)
    for row, char in enumerate("0" + "|" * (len(feeder) - 1) + clear):
        draw(row, reader, char)
    height, width = (max(at[axis] for at in grid) + 1 for axis in (0, 1))
    return "\n".join(
        "".join(grid.get((row, col), " ") for col in range(width)).rstrip()
        for row in reversed(range(height))
    )


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


def _unary(cell: int, feed: int, size: int) -> str:
    if cell < 16:
        return "b" * cell
    high, units = divmod(cell - feed, 16)
    return f"{_unary(high, feed, size)}^{'b' * units}"


ROUTES = {
    "four rows in three cells": ("_THIRDS", (False,)),
    "ignored inputs": ("essential_inputs", _every_input),
    "down columns": ("_DOWN", 0),
    "pairs over the reader": ("_OVER", (False,)),
    "climbs down past a digit": ("_spelled", _unary),
    "ground writer pairs": ("_GROUND", False),
    "feeder flips in a ground pair": ("_FLIPS", (False,)),
    "units in a ground pair's climb": ("_UNITS", (False,)),
}
