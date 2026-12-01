"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _thisthat_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 16:
        return (_thisthat_worst(n),) if n >= 3 else ()
    selector = (n - 2).bit_length()
    prefix = n - 2 - selector
    # The reserved last-axis slice places NOT exits in every needed row
    # or column. Other pairs encode the prefix, forcing 2^prefix distinct
    # residuals in one layer, at least 4*sqrt(T) from n=16.
    return (
        "".join(
            "1001" if j < prefix and i >> j & 1 else "1010"
            for i in range(1 << prefix)
            for j in range(1 << selector)
        ),
    )
