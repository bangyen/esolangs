"""Geometry of the widest generated serpentine with all n inputs essential.

A diagram program has no ``Xs1`` index line, nor a paired lookup's decoder; its
terms are loose bounds.
"""

from esolangs.generation.projection import essential_inputs
from esolangs.languages.two_d_reverse.descriptor import TEMPLATE_CHAR
from esolangs.languages.two_d_reverse.generator import _chars, _layout, _lookup
from esolangs.languages.two_d_reverse.interpreter import _BACK, _SLASH, _STEP, _Image

#: A cell, a heading and the value under pointer 1, if known.
type _Value = tuple[int, int] | None
type _Path = tuple[int, int, int, _Value]


def geometry(n: int, _: str) -> dict[str, int]:
    """Count vertical inputs, memory rows and columns, and the right turn."""
    vertical = max(1, (n - 2) // 2)
    rows = 1 << vertical
    columns = 1 << (n - vertical)
    # A full stored row keeps every input essential if another row varies.
    right = max(2 * n + 5, 3 + 3 * n + columns, 3 * columns)
    return {"V": vertical, "B": rows, "A": columns, "R": right}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """The geometry of the route whose largest size bounds the shipped one.

    From n=7 that is the paired lookup: one input fewer, and a widest row of
    three commands and a step a cell.
    """
    if n < 7:
        return geometry(n, _)
    vertical = (n - 3) // 2
    columns = 1 << (n - 1 - vertical)
    return {"V": vertical, "B": 1 << vertical, "A": columns, "R": 4 * columns}


def _paired_line(lines: list[str]) -> int | None:
    """The index line of a paired lookup, 9 rows above its decoder's ``/Xx1``."""
    mark = (i for i, line in enumerate(lines) if line.startswith("/Xx1"))
    return next((i - 9 for i in mark), None)


def _diagram(program: str) -> tuple[int, int] | None:
    """A diagram program's rows and padded width, or None for a lookup."""
    lines = program.split("\n")
    if len(lines) == 1 or any(line.startswith(("Xs1", "/Xx1")) for line in lines):
        return None
    return len(lines), max(map(len, lines))


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Only rows and the turn column affect the longest path.

    D is a diagram's longest path over both outcomes of each test, plus the
    print step: eastward stages never meet a cell twice one way.  A lookup's
    D is 0.  E is the cost of a lookup's exit beyond the two-command test.
    """
    if _diagram(program):
        # Either setter runs straight on, as a blank does.
        path = _longest_path(_Image(program.replace(TEMPLATE_CHAR, " "))) + 1
        return {"B": 0, "R": 0, "E": 0, "D": path}
    lines = program.split("\n")
    if len(lines) == 1:
        return {"B": 0, "R": 0, "E": 0, "D": len(lines[0]) + 1}
    paired = _paired_line(lines)
    if paired is None:
        line = next(i for i, text in enumerate(lines) if text.startswith("Xs1"))
        leave = 4
    else:
        # The decoder's longest path, an upper-lane pair of two commands.
        line = paired
        leave = 35 if line == 5 else 34
    return {"B": (line - 1) // 2, "R": len(lines[line]) - 2, "E": leave, "D": 0}


def _longest_path(image: _Image) -> int:
    """Count the cells of the longest run from ``$`` to ``@``.

    A state is a cell, a heading and the value under pointer 1, unknown (None)
    once the pointer steps: the first test on it takes both outcomes, and a
    join's ``x`` then turns by the value its own path left.
    """
    start = (*image.start, 0, None)
    longest: dict[_Path, int] = {}
    open_: set[_Path] = set()
    stack: list[_Path] = [start]
    while stack:
        state = stack[-1]
        after = _successors(image, state)
        pending = [child for child in after if child not in longest]
        if pending:
            assert open_.isdisjoint(pending), "a diagram's run revisits a state"
            open_.add(state)
            stack += pending
        else:
            longest[state] = 1 + max((longest[child] for child in after), default=0)
            open_.discard(state)
            stack.pop()
    return longest[start]


def _written(command: str, value: _Value, dx: int, dy: int) -> _Value:
    """Return the value under pointer 1 after one command heading (dx, dy)."""
    if command in "1s":  # a step, or the last swap before ``@``
        return None
    if command == "+" and value is not None:
        return value[0] + dx, value[1] - dy
    if command == "C" and value is not None and not dy:
        return value[1] * dx, -value[0] * dx
    return value


def _successors(image: _Image, state: _Path) -> list[_Path]:
    """Step one command; an unknown cell is an input, (0, 0) or (1, 0)."""
    x, y, heading, value = state
    command = image.grid[y][x]
    if command == "@":
        return []
    values = [value]
    if command in "Xx" and value is None:
        values = [(0, 0), (1, 0)]
    after: list[_Path] = []
    for held in values:
        turn = heading
        if command in "Xx":
            assert held is not None
            north = held == (0, 0) if command == "X" else held[0] != 0
            turn = (_SLASH if north else _BACK)[heading]
        elif command in "/\\":
            turn = (_SLASH if command == "/" else _BACK)[heading]
        dx, dy = _STEP[turn]
        cell = (x + dx) % image.width, (y + dy) % image.height
        after.append((*cell, turn, _written(command, held, dx, dy)))
    return after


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
    if (shape := _diagram(program)) is not None:
        return {"W": _diagram_workspace(n, program, *shape)}
    if len(lines) == 1:
        result = program.endswith("+@")
        memory = inputs + result * (_bits(n) + 3)
        return {"W": memory + _pair(len(program) - 1, 0) + _pair(n, 0) + 3}
    if (paired := _paired_line(lines)) is not None:
        return {"W": _paired_workspace(n, lines, paired)}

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
            output = _pair(-1, y) + _pair(1, 0) if on else 0
            memory1 = (
                inputs - missing_x[c] - missing_y[r] + max(transient, swap + output)
            )
            exit_pointers = _pair(-1, y if on else 0) + _pair(-c, r)
            joint = max(joint, memory1 + max(writing, exit_pointers))
    # The return corner attains both program-coordinate widths. The heading
    # takes two bits and the halt flag one; input is embedded in the grid.
    return {"W": joint + memory2 + _pair(right + 1, line) + 3}


def _paired_workspace(n: int, lines: list[str], line: int) -> int:
    """A bound on a paired lookup's peak: every component at its own largest.

    A pair's cell is (+-1, 0), (0, -1) or (+-2, 0).  Swapped in, its tests
    leave a horizontal value of at most 3 either way beside one output mark.
    """
    rows = (line - 1) // 2
    memory2 = columns = 0
    for r in range(rows):
        codes = lines[2 * (rows - 1 - r)][1:].rstrip("./").split("2")
        columns = max(columns, len(codes))
        unit = 1 if r % 2 else -1
        # Either way round, a row is drawn west to east: the last cell is c = 0.
        for c, code in enumerate(reversed(codes)):
            if code:
                value = (0, -1) if "C" in code else (code.count("+") * unit, 0)
                memory2 += _pair(-c, r) + _pair(*value)
    inputs = sum(_bits(i) + 3 for i in range(n))
    work = _pair(n, -2) + _pair(-3, 0) + _pair(n, -2) + _pair(1, 0)
    pointers = _pair(n, -2) + _pair(1 - columns, rows - 1)
    ahead = _pair(max(map(len, lines)) - 1, len(lines) - 1) + 3
    return inputs + memory2 + work + pointers + ahead


def _diagram_workspace(n: int, program: str, rows: int, width: int) -> int:
    """A bound on a diagram's peak, component by component.

    Only input cells 0..n-1 are written.  Each ``+`` runs heading east, at
    most once a run, so horizontal values stay in 0..1+P for P pluses; ``C``
    only meets an untouched input, leaving vertical 0 or -1.  Memory 2
    gets at most the input ``s`` swaps in; pointer 1 stays in 0..n and
    pointer 2 at the origin.
    """
    tag = _bits(1 + program.count("+"))
    memory1 = sum(_bits(i) + 1 + tag + 2 for i in range(n))
    memory2 = _pair(0, 0) + _pair(1, 0)
    pointers = _pair(n, 0) + _pair(0, 0)
    return memory1 + memory2 + pointers + _pair(width - 1, rows - 1) + 3


def route_sizes(table: str) -> dict[str, int]:
    """The lookup route's length; the shipped program is never longer.

    A constant table ships its own fixed program.
    """
    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    if not used:
        return {"lookup": len(_layout(table).source)}
    return {"lookup": _chars(_lookup(table, n, used))}
