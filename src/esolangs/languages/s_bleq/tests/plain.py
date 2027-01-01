"""The simplest S*bleq generator found: print the cell at the row's address."""


def plain(table: str) -> str:
    """Store each answer's complement, and take it off the byte 49.

    The load starts at the last row and moves down by the weight of each input
    read as 0.
    """
    n = len(table).bit_length() - 1
    data = 5 + 3 * n
    code = data + len(table)
    pointer = code + 6 * n + 1
    cells = [0, 0, 3, code, 49]
    for i in range(n):
        # 49 less the byte is 0 for a 1, which skips the next subtraction.
        cells += [49, 1 << (n - 1 - i), code + 6 * (i + 1)]
    cells += [1 - int(answer) for answer in table]
    for slot in range(5, data, 3):
        cells += [slot, -2, slot + 2, pointer, slot + 1, 0]
    # The print's own -3 is its jump target and the stop's, branch or not.
    printed = pointer + 2
    cells += [4, code - 1, 0, -3, 4, printed, 0, 0, printed]
    return " ".join(map(str, cells))


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("readings", lambda _, n: [list(range(n))]),
    "packed rows": ("_packed", ...),
    "one fraction": ("_fraction", ...),
    "halves and quarters": ("_SPLITS", (1,)),
    "state walk": ("unbroken_walks", ()),
    "summed reads": ("sbleq_summed", None),
    "class counts": ("sbleq_classed", None),
}
