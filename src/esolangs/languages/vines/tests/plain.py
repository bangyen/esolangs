"""The simplest Vines generator: a column writes the table, a reader takes a cell.

``b`` steps the writer a cell a row and ``@`` writes ``F`` at each 1.  The
inputs of a hex digit stand side by side: leaves shift each seed to its bit, and
merges fold them into one vine that runs to the reader and nudges its pointer.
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

    writer = "b".join("@" * int(answer) for answer in cells).rstrip("b")
    # Stems size the memory: two cells a byte, the answer's last.
    size = f"{len(table) // 2 + 1:X}"
    reader = 3 + 2 * len(size)
    draw(0, 4, " ".join(size))
    draw(1, 3, " ".join("\\" * len(size)))
    starts = accumulate(digits, lambda at, inputs: at + 2 * inputs + 1, initial=0)
    # One input alone has no row for the leaves of a digit's middle bits.
    drawn = [
        (reader + 1 + at, DIGITS[m][0], DIGITS[m][1][: 4 if n == 1 else None])
        for at, m in zip(starts, digits, strict=False)
    ]
    rise = max(len(rows) for _, _, rows in drawn)
    pointer = {}
    for left, leaves, rows in drawn:
        for row, text in enumerate(rows):
            draw(row, left, text)
        at = left + leaves
        for row in range(len(rows), rise):
            draw(row, at, "|")
        for row, col in enumerate(range(at - 1, reader, -1), rise):
            draw(row, col, "\\")
        pointer[rise + at - 1 - reader] = "^"
    top = max(pointer) + 1
    spine = "0" + "".join(pointer.get(row, "|") for row in range(1, top)) + "*qd@"
    for row, char in enumerate("F" + writer):
        draw(row, 0, char)
    for row, char in enumerate(spine):
        draw(row, reader, char)
    height, width = (max(at[axis] for at in grid) + 1 for axis in (0, 1))
    return "\n".join(
        "".join(grid.get((row, col), " ") for col in range(width)).rstrip()
        for row in reversed(range(height))
    )


def _every_input(_: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "ignored inputs": ("essential_inputs", _every_input),
    "column pairs": ("_pairs", 1),
    "down columns": ("_ways", lambda span: (span, 0)),
    "state walk": ("_walk", None),
}
