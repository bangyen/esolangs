"""The simplest Subleq generator found: print the cell at the row's address."""


def plain(table: str) -> str:
    """Store each answer's complement, and take it off the byte 49.

    The load starts at row 0 and moves up by the weight of each input read as 1.
    """
    n = len(table).bit_length() - 1
    weights, code = 6, 6 + n
    load = code + 9 * n
    cells = [0, 0, code, 48, 0, 49, *(-(1 << i) for i in reversed(range(n)))]
    for i in range(n):
        # The byte less 48 is 0 for a 0, which skips the next subtraction.
        cells += [-1, 4, 0, 3, 4, code + 9 * (i + 1), weights + i, load, 0]
    cells += [load + 9, 5, 0, 5, -1, 0, 0, 0, -1]
    cells += [1 - int(answer) for answer in table]
    return " ".join(map(str, cells))


def _unprojected(table: str, n: int) -> tuple[tuple[int, ...], str]:
    return tuple(1 << i for i in reversed(range(n))), table


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("input_weights", _unprojected),
    "packed rows": ("_packed", ...),
    "state walk": ("unbroken_walks", ()),
    "summed reads": ("subleq_summed", None),
}
