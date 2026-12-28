"""The simplest bit~ generator: step to the answer of the row number."""


def plain(table: str) -> str:
    """Answers lie at cells 8, 11, ..., a lane of ones beside them, the digits right.

    A read's bit moves the pointer 3 cells a unit of its input's weight.  The
    answer then runs the lane to its end, and one more place on a 1.
    """
    n = len(table).bit_length() - 1
    end = 3 * len(table) + 9
    cells = {end + at for at in (3, 6, 10, 11, 19, 20, 24)}
    for row, bit in enumerate(table):
        cells |= {9 + 3 * row} | ({8 + 3 * row} if bit == "1" else set())
    at = max(cells)
    code = ""
    for cell in sorted(cells, reverse=True):
        code += "<" * (at - cell) + "~"
        at = cell
    for i in range(n):
        code += "<" * (7 if i else at) + ")" + ">" * 7
        code += "{" + ">>>" * (1 << (n - 1 - i)) + "}"
    return code + ">{>{>>>}~<}>{>>>}>>>>>>>>("


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: ([1 << place for place in reversed(range(n))], table),
    ),
    "weighted sums": ("signed_sum", None),
    "marked blocks": ("_blocks", ...),
    "pointer-shift fold": ("_shifted", ...),
    "walk": ("machine", None),
}
