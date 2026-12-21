"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric


# A single interior one retains the full positional source maximum.
# At n=7 the execution and workspace formulas are attained only by a
# six-input projection: AND on six inputs keeps the padded index
# (64+n+3 steps, 536 written bits) where the blocks run shorter.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = asymmetric(n)
    if n == 6:
        # Few zeros keep the padded index, and one in the last row is deleted last.
        tables += ("1" * 54 + "01111110" + "10",)
    if n == 7:
        tables += (("0" * 63 + "1") * 2,)
    return tables
