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
    """Price the packed index: c = ceil((n-2)/7) digits of b = ceil((n-2)/c) bits.

    Each bank walks past two more cells a digit, and each digit plants
    2^b in every digit below it.
    """
    if n < 8:
        return {"D": 0}
    cells = -(-(n - 2) // 7)
    bits = -(-(n - 2) // cells)
    extra = cells - 3
    fixed = {1: 121, 2: 126}.get(cells, 134 + extra * (7 * extra + 53) // 2)
    plants = cells * (cells - 1) * ((1 << (bits - 1)) - bits)
    return {"D": 2 * cells * n + plants + fixed}
