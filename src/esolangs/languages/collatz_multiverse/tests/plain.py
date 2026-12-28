"""The simplest Collatz Multiverse generator found: a line a row, at its number."""


def plain(table: str) -> str:
    """Mark the lines of the rows that answer 1, then index by the row read."""
    n = len(table).bit_length() - 1
    weights = [1 << at for at in reversed(range(n))]
    plan = {}
    todo = [48, *weights]
    while todo:
        value = todo.pop()
        if value > 2 and value not in plan:
            rest = (value - 2) % 4
            plan[value] = (value - rest) // 2, rest
            todo += plan[value]
    lines = ["k1=z x+lineNumber", "k2=z x+lineNumber"]
    for value, (half, rest) in sorted(plan.items()):
        # An odd number doubles; an even one would halve.
        lines += [f"k{value}=z x+k{half}"]
        lines += [f"k{value}=k2 x+{f'k{rest}' if rest else 'zero'}"]
    lines.append("b=z x+lineNumber")
    # A row that answers 0 leaves its line for a read.
    reads = [f"w{at}=z x+input" for at in range(n)]
    for answer in table[1:]:
        spare = reads.pop(0) if answer == "0" and reads else "z=z x+z"
        lines.append("A[lineNumber]=z x+k1" if answer == "1" else spare)
    lines += reads
    if table[0] == "1":
        lines.append("A[b]=z x+k1")
    before = "b"
    for at, weight in enumerate(weights):
        lines.append(f"w{at}=k{weight} x+{before}")
        before = f"w{at}"
    return ",NOT PRINT.\n".join([*lines, f"A[w{n - 1}]=k1 x+k48,DO PRINT."])


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": ("essential_inputs", lambda _, n: list(range(n))),
    "weights": ("signed_sums", ()),
    "state walk": ("machine", None),
    "quotient cells": ("quotient_cells", ...),
    "pooled cell": ("pooled_cell", ...),
    "arrays of constants": ("quotients._base", 0),
}
