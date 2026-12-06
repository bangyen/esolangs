"""Named witnesses for the generated resource bounds."""


# From arity two, OR uses every input and has N = 2^T - 2.  From n=7 OR's
# one run folds, so a zero in every 32-row block, at an offset its block
# number names, keeps every 64-row span mixed and every input essential:
# N stays as wide as 2^T - 1 and no run is written as a power.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    width = 2**n
    return (
        "0" + "1" * (width - 1),
        "".join("0" if row % 32 == row // 32 % 32 else "1" for row in range(width)),
    )
