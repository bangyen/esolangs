"""Named witnesses for Chicken resource bounds."""

from esolangs.languages.chicken.proof_formulas import loop_width
from tests.support.witness_tables import on_inputs


def _largest_source(n: int) -> str:
    """Set the largest affordable weight while keeping all inputs essential."""
    width = 1 << n
    ones = min(width - 1, width // 2 + 8)
    rows = ["0"] * width
    for bit in range(n):
        rows[1 << bit] = "1"
    remaining = ones - n
    for row in range(1, width):
        if not remaining:
            break
        if rows[row] == "0":
            rows[row] = "1"
            remaining -= 1
    return "".join(rows)


def _longest_run(n: int) -> str:
    """Fold n - M upper halves, exit a zero last quarter, loop over M inputs.

    One zero opens each other quarter, so every input is essential and only
    the last quarter is constant; the ones force inversion, storing zeros.
    """
    width = loop_width(n)
    quarter = 1 << (width - 2)
    core = "".join(("0" + "1" * (quarter - 1)) * 3) + "0" * quarter
    table = core
    while len(table) < 1 << n:
        table += "0" * len(table)
    return table


def resource_tables(n: int) -> tuple[str, ...]:
    """Keep every variable essential and maximize nonconstant imbalance."""
    longest = (_longest_run(n),) if n >= 10 else ()
    if n in (7, 8):
        # Ignoring input 1 breaks the input loop's consecutive run.
        gap = (0, *range(2, n))
        longest = (on_inputs(_largest_source(n - 1), gap, n),)
    return ("0" + "1" * ((1 << n) - 1), _largest_source(n), *longest)
