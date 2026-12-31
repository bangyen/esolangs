r"""The simplest 2D-Reverse generator: the table in memory 2, a cell a row.

One path writes the table, climbing the even rows and descending the odd ones, and
the index line under it moves memory pointer 2 to the row's cell, a block an input:
the first inputs' blocks step it up, the others' west.  Under it a loop marks
the cell (-1, 0) of memory 1 by the answer and runs everything back, and the
run ends west of ``$`` on that cell, set to the answer, with memory pointer 2
stepped onto (-1, 0) too and the halt on the east edge.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    high = (n - 1) // 2
    low = n - high
    wide = 1 << (low - 1)
    grid: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str) -> None:
        for at, char in enumerate(text, x):
            grid[at, y] = char

    def cell(up: int, west: int) -> str:
        # Input i steps 2**i cells, so the first is the lowest bit of its half.
        bits = [up >> i & 1 for i in range(high)] + [west >> i & 1 for i in range(low)]
        return "+s" * int(table[int("".join(map(str, bits)), 2)])

    for up in range(1 << high):
        for half in (0, 1):
            cells = [cell(up, half * wide + west) for west in range(wide)]
            if up % 2:
                text = ("/2", "2\\")[half] + "2".join(cells[::-1])
            else:
                text = ("\\2" if up else "\\/", "2/")[half] + "2".join(cells)[::-1]
            put(0, 2 * up + half, text)
    rows = 2 << high
    put(0, rows, "/.$" + "?1" * n)
    put(0, rows + 1, "\\\\" + "2" * (wide - 1 if high else 2 * wide - 1))
    line = rows + 3
    put(0, line, "/   /1")
    x = 6
    for i in range(n):
        if i < high:
            put(x, line - 1, "/\\")
            put(x, line, "xX1")
            for step in range(1 << i):
                put(x, line + 1 + step, "2.")
            put(x, line + 1 + (1 << i), "\\/")
            x += 3
        else:
            span = 1 << (i - high)
            put(x, line - 1, "/" + "2" * span + "\\")
            put(x, line, "x" + " " * span + "X1")
            put(x, line + 1, "\\" + "." * span + "/")
            x += span + 3
    bottom = max(y for _, y in grid) + 1
    cleanup = (
        " \\ \\  /+\\",
        "2+1/  s",
        "/   xsx X+\\",
        "      \\ /",
        "\\         /",
    )
    for y, text in enumerate(cleanup, bottom):
        for at, char in enumerate(text):
            if char != " ":
                grid[at, y] = char
    grid[max(at for at, _ in grid), bottom + 1] = "@"
    drawn = [""] * (max(y for _, y in grid) + 1)
    for (at, y), char in sorted(grid.items()):
        drawn[y] = drawn[y].ljust(at) + char
    return "\n".join(drawn)


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "two rows a cell": ("_pairings", ()),
    "four rows a cell": ("_QUADS", False),
    "diagram": ("_diagram", None),
    "signed weights": ("signed_sum", None),
}
