"""Named witnesses for the generated resource bounds."""


# One-cell runs at both ends: no sum of the inputs shortens them.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    half = 1 << (n - 1)
    if n < 3:
        return ()
    return (
        "0" + "1" * ((1 << n) - 2) + "0",
        "110" + "1" * ((1 << n) - 4) + "0",
        "10" + "1" * (half - 2) + "0" * (half - 2) + "10",
    )
