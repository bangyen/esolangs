"""Source terms for default pair-tree execution."""


def _constant(n: int, program: str) -> bool:
    """Whether ``program`` is the compact constant build.

    The complete compact template distinguishes it from mirrored nonconstant
    and width layouts; a first-character test confuses their loader primers.
    """
    return program == "$-" * n + ">" * n + ("-*" if program.endswith("-*") else "*")


def layout_terms(n: int, program: str) -> dict[str, int]:
    """Identify the compact constant and its value."""
    return {"C": int(_constant(n, program)), "B": int(program.endswith("-*"))}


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
    if not any(">" * (n + 1) in line for line in lines):
        return {"P": 0}
    tape = n + 2 + program.count("*") // 2
    height, width = len(lines), max(map(len, lines))
    return {
        "P": sum(max(1, x.bit_length()) for x in (height - 1, width - 1, tape - 1))
        + tape
        + 5
    }
