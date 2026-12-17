"""Tubes source terms: a diagram's step bound from its drawn cells."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a diagram's or a plane's drawn cells, or 0 for a row lookup.

    A diagram path only steps east, north or south, but for one west step
    onto a fresh cell under each three-child bus, so it never enters a cell
    twice.  A plane's snake, return columns, gadget arms, band and climb are
    each entered once.  The diagram reads input 0 on its start row; a plane
    climbs through its ``╜``.  The row lookup does neither.
    """
    start = next(row for row in program.split("\n") if "▶" in row)
    if "◇" not in start and "╜" not in program:
        return {"K": 0}
    return {"K": sum(ch not in " \n" for ch in program)}
