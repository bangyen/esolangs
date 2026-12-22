"""Resource bounds read off a program, and the box a full table takes."""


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
