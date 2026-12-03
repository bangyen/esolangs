"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity as _parity


# Parity, complemented at odd n, ends 1 then 0; one more 1 at row 0 or 1
# makes 1 the strict majority with every input essential.  Row T - 2 then
# scans every row past the doublings of the all-ones prefix, and row T - 1
# jumps to the 0 halt line from the last label.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    table = list(_parity(n) if n % 2 == 0 else _parity(n).translate({48: 49, 49: 48}))
    flip = table.index("0")
    table[flip] = "1"
    return ("".join(table),)
