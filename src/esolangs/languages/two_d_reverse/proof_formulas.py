"""Geometry of the widest generated serpentine with all n inputs essential."""


def geometry(n: int, _: str) -> dict[str, int]:
    """Count vertical inputs, memory rows and columns, and the right turn."""
    vertical = max(1, (n - 2) // 2)
    rows = 1 << vertical
    columns = 1 << (n - vertical)
    # With two rows, a full stored row forces the other empty; no column
    # input could then be essential. One missing cell suffices.
    ones = columns - int(rows == 2 and columns > 1)
    right = max(2 * n + 5, 3 + 3 * n + columns, columns + 2 * ones)
    return {"V": vertical, "B": rows, "A": columns, "R": right}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Only rows and the turn column affect the longest path."""
    layout = geometry(n, program)
    return {key: layout[key] for key in ("B", "R")}


def _bits(x: int) -> int:
    return max(1, x.bit_length()) + (x < 0)


def _pair(x: int, y: int) -> int:
    return _bits(x) + _bits(y)


def _missing_marks(positions: list[int]) -> list[int]:
    """Input-mark bits absent at each coordinate, in low-bit-first order."""
    costs = [0]
    for i in positions:
        mark = _bits(i) + 3
        costs = [cost + mark for cost in costs] + costs
    return costs


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Exact component peaks for the costliest reachable table cell."""
    lines = program.splitlines()
    inputs = sum(_bits(i) + 3 for i in range(n))
    if len(lines) == 1:
        result = program.endswith("+@")
        memory = inputs + result * (_bits(n) + 3)
        return {"W": memory + _pair(len(program) - 1, 0) + _pair(n, 0) + 3}

    line = next(i for i, text in enumerate(lines) if text.startswith("Xs1"))
    index = lines[line]
    right = len(index) - 2
    vertical: list[int] = []
    horizontal: list[int] = []
    pos = 3
    for i in range(n):
        if index[pos] == "x":
            end = index.index("X", pos)
            (vertical if end == pos + 1 else horizontal).append(i)
            pos = end + 1
        pos += 1
    rows, columns = 1 << len(vertical), 1 << len(horizontal)
    inverted = lines[line + 1].startswith("1")
    missing_y = _missing_marks(vertical)
    missing_x = _missing_marks(horizontal)

    stored = []
    transient = memory2 = 0
    for r in range(rows):
        data = lines[2 * (rows - 1 - r)][1:right].strip(".")
        blocks = data.split("2")
        blocks.reverse()
        stored.append(blocks)
        value = _pair(1 if r % 2 else -1, 0)
        for c, block in enumerate(blocks):
            if block:
                memory2 += _pair(-c, r) + value
                transient = max(transient, _pair(n, 0) + value)

    writing = _pair(n, 0) + _pair(1 - columns, rows - 1)
    joint = 0
    for r, blocks in enumerate(stored):
        for c, block in enumerate(blocks):
            on = bool(block)
            y = 1 if on else -1
            swap = _pair(-1, 0) + _pair(1 if r % 2 else -1, 0) if on else 0
            output = _pair(-1, y) + _pair(1, 0) if on != inverted else 0
            memory1 = (
                inputs - missing_x[c] - missing_y[r] + max(transient, swap + output)
            )
            exit_pointers = _pair(-1, y if on or inverted else 0) + _pair(-c, r)
            joint = max(joint, memory1 + max(writing, exit_pointers))
    # The return corner attains both program-coordinate widths. The heading
    # takes two bits and the halt flag one; input is embedded in the grid.
    return {"W": joint + memory2 + _pair(right + 1, line) + 3}
