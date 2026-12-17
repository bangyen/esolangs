"""Named witnesses for the generated resource bounds."""

#: Exhaustive size maxima at n = 1..4: nearly alternating, so the drop list
#: holds T - 1 changes until the tree undercuts it.
_SIZE = ("10", "1101", "11010101", "1011010101010101")


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_SIZE[n - 1],) if n <= len(_SIZE) else ()
