"""Named witnesses for the generated resource bounds."""


# A single interior one retains the full positional source maximum.
# At n=7 the execution and workspace formulas are attained only by a
# six-input projection: AND on six inputs keeps the padded index
# (64+n+3 steps, 536 written bits) where the blocks run shorter.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = ("01" + "0" * ((1 << n) - 2),) if n >= 2 else ()
    if n == 7:
        tables += (("0" * 63 + "1") * 2,)
    return tables
