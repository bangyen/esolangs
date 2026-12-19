"""Named witnesses for the generated resource bounds."""


# OR: every input essential, the tallest writer with the most @ rows, and
# the last cell written after the read.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return ("0" + "1" * ((1 << n) - 1),)
