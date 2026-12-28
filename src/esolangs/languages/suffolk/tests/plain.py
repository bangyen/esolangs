"""The simplest Suffolk generator: count the table's steps below the row.

``!`` is the only write: it adds one to a cell, takes off the accumulator and
stops at 0.  Cell 0 reaches 0 as many rounds from the end as the row's number,
and only then does a step count.  The answer is the steps down less those up.
"""

from esolangs.generation.projection import WeightedLookup

DOWN, TWO, FALLS, RISES, SUMS = range(5)


def add(cell: int) -> str:
    return ">" * cell + "<"


def take(cell: int) -> str:
    """Set the cell to one more, less the accumulator."""
    return ">" * cell + "!"


def one(cell: int) -> str:
    return add(cell) + take(cell)


def negate(bit: int, cell: int) -> str:
    """Set ``cell`` to 1 if ``bit`` is 0, else to 0."""
    return add(cell) + add(bit) + take(cell)


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    valid = SUMS + n
    code = [take(DOWN), *(one(SUMS + k) for k in range(n))]
    for k in range(n):
        code += [one(DOWN), take(DOWN) * 47, ",!"]
        if k == n - 1:
            # Past the input's end the cell keeps 49, not a bit: valid <- 1 + bit, or 0.
            code += [one(valid), add(DOWN), take(valid)]
        code += [add(DOWN), take(SUMS + k)]
    code += [one(DOWN), take(DOWN) * (2 * len(table) - 3)]
    code += [add(SUMS + k) * (1 << n - 1 - k) for k in range(n)]
    code += [take(DOWN), one(TWO), take(TWO), negate(TWO, FALLS), negate(TWO, RISES)]
    after = "0"
    for row, answer in reversed([*enumerate(table)]):
        if row < len(table) - 1:
            code += [add(TWO), take(DOWN)]
        if answer != after:
            code += [add(DOWN), take(RISES if answer == "1" else FALLS)]
        after = answer
    if after == "1":
        code.append(take(FALLS))
    code += [add(RISES), take(FALLS)]
    # A record cut short has valid = 0: DOWN <- 1, RISES <- 0, TWO <- 4, and 12
    # reads of TWO clear the 47 in DOWN and the answer in FALLS; else they read 0.
    code += [negate(valid, DOWN), negate(DOWN, RISES), negate(RISES, TWO)]
    code += [add(RISES) + take(TWO)] * 3
    code += [one(DOWN), take(DOWN) * 45, add(TWO) * 12, take(DOWN)]
    code += [add(TWO), take(FALLS), add(DOWN), add(FALLS), "."]
    return "".join(code)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << i for i in range(n))[::-1], table),
    ),
    "quarter sweep": ("quarter_sweep", None),
    "signed weights": ("signed_lookups", []),
    "state walk": ("walk", None),
}
