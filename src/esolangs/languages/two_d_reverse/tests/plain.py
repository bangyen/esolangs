r"""The simplest 2D-Reverse generator: the table in memory 2, a cell a row.

The input row lies under a serpentine that writes the table, and the index line
under both moves memory pointer 2 to the row's cell, a block an input.  The
highest inputs' blocks step it down, the others' west.
"""


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    high = max(1, (n - 2) // 2)
    low = n - high
    grid: dict[tuple[int, int], str] = {}

    def put(x: int, y: int, text: str) -> None:
        for at, char in enumerate(text, x):
            grid[at, y] = char

    # Input i steps 2**i cells, so the first is the lowest bit of its half.
    lines = []
    for down in range(1 << high):
        cells = []
        for west in range(1 << low):
            bits = [down >> i & 1 for i in range(high)]
            bits += [west >> i & 1 for i in range(low)]
            answer = table[int("".join(map(str, bits)), 2)]
            cells.append("+s" if answer == "1" else "")
        lines.append("2".join(cells if down % 2 == 0 else cells[::-1]))
    line = 2 * len(lines) + 1
    index = 4 + n + 2 * high + sum((1 << i) + 2 for i in range(low))
    right = max(index, 2 * n + 5, max(map(len, lines)) + 1)
    for down, text in enumerate(lines):
        y = line - 3 - 2 * down
        put(0, y, "/" + text if down % 2 else "\\" + text[::-1])
        if down < len(lines) - 1:
            grid[0, y - 1] = "2"
    put(1 + len(lines[-1]), 0, "." * (right - len(lines[-1])) + "/")
    put(0, line - 2, "/+@$" + "?1" * n)
    grid[0, line - 1] = "1"
    put(0, line, "Xs1" + "." * (right - 2) + "\\")
    grid[0, line + 1] = "@"
    x = 3
    for i in range(n):
        if i < high:
            put(x, line - 1, "/\\")
            put(x, line, "xX1")
            for step in range(1 << i):
                put(x, line + 1 + step, ".2")
            put(x, line + 1 + (1 << i), "\\/")
            x += 3
        else:
            span = 1 << (i - high)
            put(x, line - 1, "/" + "2" * span + "\\")
            put(x, line, "x" + " " * span + "X1")
            put(x, line + 1, "\\" + "." * span + "/")
            x += span + 3
    rows = [""] * (max(y for _, y in grid) + 1)
    for (at, y), char in sorted(grid.items()):
        rows[y] = rows[y].ljust(at) + char
    return "\n".join(rows)


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "two rows a cell": ("_paired", None),
    "diagram": ("_diagram", None),
    "signed weights": ("signed_sum", None),
}
