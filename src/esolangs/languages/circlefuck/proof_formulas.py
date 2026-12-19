"""Executed command and written-state bounds."""

from esolangs.languages.circlefuck.interpreter import parse


def execution_terms(n: int, program: str) -> dict[str, int]:
    """U: the individual or batched reader tally on the initial tape.

    C marks a constant program: its reads, two moves, the print and the halt.
    """
    if program.startswith("," * n + "<.@"):
        return {"C": 1, "U": 0}
    cells = parse(program)
    return {"C": 0, "U": sum(cells[1 : n + 1]) if n < 3 else cells[n + 1]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Measure the initial tape, its extent and the data origin."""
    cells = parse(program)
    return {
        "B": sum(max(1, cell.bit_length()) for cell in cells),
        "R": len(cells),
        "A": cells.index(ord("@")),
    }


def size_terms(n: int, _: str) -> dict[str, int]:
    """Credit even digits: c(c-1)(57 - 2^(b-1) + b) for c cells of b bits."""
    cells = -(-n // 7)
    bits = -(-n // cells)
    return {"D": cells * (cells - 1) * (57 - (1 << (bits - 1)) + bits)}
