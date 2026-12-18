"""Source terms for default pair-tree execution."""


def _constant(n: int, program: str) -> bool:
    """Whether ``program`` is the compact constant build.

    The complete compact template distinguishes it from mirrored nonconstant
    and width layouts; a first-character test confuses their loader primers.
    """
    return program == "$-" * n + ">" * n + ("-*" if program.endswith("-*") else "*")


def _chunked(n: int, lines: list[str]) -> bool:
    """Whether ``lines`` draw the chunk route: only its mux walks n+1 cells right."""
    return any(">" * (n + 1) in line for line in lines)


def layout_terms(n: int, program: str) -> dict[str, int]:
    """C and B identify the compact constant; K caps a chunk route's steps.

    K is 0 for any other layout.  The chunk route's beam never climbs (see
    :func:`packed_terms`) and moves west only on the loader's return row
    and the bus rows, so it runs 2L + 2 cells over the loader's two rows
    (L its length), at most W - 1 east through the top tree to the bus
    column, at most W + 3 west back along the bus rows, at most W east
    through the mux, and at most H - 1 south: 2L + 3W + H + 3 for W the
    longest row and H the rows.  Within 15 of the measured worst at
    n=3..12.
    """
    lines = program.split("\n")
    k = 0
    if _chunked(n, lines):
        width, height = max(map(len, lines)), len(lines)
        k = 2 * lines[0].index("\\") + 3 * width + height + 3
    return {
        "C": int(_constant(n, program)),
        "B": int(program.endswith("-*")),
        "K": k,
    }


def packed_terms(n: int, program: str) -> dict[str, int]:
    """P: a workspace ceiling for the chunk route, or 0 for any other layout.

    Only the chunk route moves left of cell 0, so only it walks n+1 cells
    right at once (from chunk cell -1-k back to answer cell n).  Its mux
    holds the only ``*``, two per chunk bit.  Each component is capped by
    its range: row and column by the grid, the column direction by two
    bits, the row direction by one (every ``/`` is entered moving west or
    south and every backslash moving east or south, so the beam never climbs),
    the tape's n+1 cells plus 2^m chunk cells and one zero by a bit each,
    the pointer by that length, and the halt and dump flags by one bit
    each.  Every component peaks on some row: random tables at n=10..12
    attain it.
    """
    lines = program.split("\n")
    if not _chunked(n, lines):
        return {"P": 0}
    tape = n + 2 + program.count("*") // 2
    height, width = len(lines), max(map(len, lines))
    return {
        "P": sum(max(1, x.bit_length()) for x in (height - 1, width - 1, tape - 1))
        + tape
        + 5
    }
