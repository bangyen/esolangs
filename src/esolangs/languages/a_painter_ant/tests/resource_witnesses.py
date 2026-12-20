"""Named witnesses for the generated resource bounds."""

from esolangs.languages.a_painter_ant.proof_formulas import corridor_cells


def corridor_workspace_attainer(n: int) -> str:
    """Ones at j and L-2 for L = floor(2T/n)-2: the paint budget, all essential.

    The east corridor then paints L cells and two answers, one at the far end;
    j = 1 only when L-2 is a power of two, whose lone input would be ignored.
    """
    size = 1 << n
    corridor = 2 * size // n - 2
    table = ["0"] * size
    table[1 if (corridor - 2) & (corridor - 3) == 0 else 0] = "1"
    table[corridor - 2] = "1"
    return "".join(table)


# One-cell runs at both ends: neither corridor direction shortens it (size);
# the balanced full corridor paints its most expensive addresses.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    half = 1 << (n - 1)
    corridor: tuple[str, ...] = ()
    if n >= 7:
        # The second is the longest lane that beats the folded scan.
        lane = corridor_cells(n) - 1
        corridor = (
            corridor_workspace_attainer(n),
            ("1" * lane).ljust(1 << n, "0"),
        )
    if n == 5:
        # A 26-cell east lane with its answers on the costliest cells.
        corridor = ("11111111111000000100000001111111",)
    return corridor + (
        (
            "0" + "1" * ((1 << n) - 2) + "0",
            "110" + "1" * ((1 << n) - 4) + "0",
            "10" + "1" * (half - 2) + "0" * (half - 2) + "10",
        )
        if n >= 3
        else ()
    )
