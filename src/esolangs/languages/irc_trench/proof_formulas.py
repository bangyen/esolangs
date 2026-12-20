"""Resource bounds read off a program, and the box a full table takes."""

from esolangs.languages.irc_trench.generator import smallest_fold


def _bits(value: int) -> int:
    return value.bit_length() or 1


def _path(source: str) -> str:
    """Return the cells layer 0 winds over, from (0, 0) through ``_``."""
    lines = source.split("\n")
    row, col, dr, dc = 0, 0, 0, 1
    cells = [lines[0][0]]
    while cells[-1] != "_":
        # Layer 0 skips the first turn, layer 1's, at (0, 1).
        if cells[-1] == "`" and len(cells) != 2:
            dr, dc = dc, -dr
        row, col = row + dr, col + dc
        cells.append(lines[row][col])
    return "".join(cells)


def execution_terms(_n: int, source: str) -> dict[str, int]:
    """Return E, the longest run.

    A wound program runs each path cell once and five ``!`` take a second
    step.  Layer 0 skips the first turn, and one cell at the last input
    whichever bit it reads; a 1 at any other input skips none.
    """
    if "\n" not in source:
        return {"E": len(source)}
    return {"E": len(_path(source)) + 3}


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Return W: the stack, both layers, the ``!`` depth and the cursor."""
    if "\n" not in source:
        table = len(source) - len(source.lstrip("01"))
        stack = table + n + 1
        layers = _bits(len(source) - 1) + n + 6
        return {"W": stack + layers + 1 + _bits(n)}
    path = _path(source)
    height, width = source.count("\n") + 1, max(map(len, source.split("\n")))
    # Every ``0`` runs once, with ones before the last input and a 0 there;
    # an ignored input's bit stays, and the answer tops them.
    ignored = path.count("?") - path.count("?#")
    stack = path.count("0") + ignored + 1
    # Each layer is a row, a column, a heading to 3 and a running flag.
    layers = 2 * (_bits(height - 1) + _bits(width - 1) + 3)
    return {"W": stack + layers + 1 + _bits(n)}


def size_terms(n: int, _source: str) -> dict[str, int]:
    """Return J row inputs and C columns of the smallest box around a full table."""
    fold = smallest_fold([1 << i for i in reversed(range(n))])
    if fold is None:
        return {"C": 0, "J": 0}
    height, width = fold.size
    return {"C": width, "J": (height - 2).bit_length() - 1}
