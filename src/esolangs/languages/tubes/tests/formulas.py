"""Tubes source terms: a diagram's step bound from its drawn cells."""


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a diagram's drawn cells, or 0 for a lookup.

    A diagram path only steps east, north or south, but for one west step
    onto a fresh cell under each three-child bus. The spatial tree follows
    disjoint branches. Neither route enters a cell twice. The diagram reads
    input 0 on its start row. The lookup starts reading after that row.
    """
    start = next(row for row in program.split("\n") if "▶" in row)
    if "◇" not in start:
        return {"K": 0}
    return {"K": sum(ch not in " \n" for ch in program)}
