"""Named witnesses for the generated resource bounds."""

#: Exhaustive size maxima at n = 1..4: nearly alternating, so the drop list
#: holds T - 1 changes until the tree undercuts it.
_SIZE = ("10", "1101", "11010101", "1011010101010101")


def _shifted(n: int, j: int) -> str:
    """Alternation ``10...`` repeating entry ``j - 1``: T - 2 changes."""
    alt = "10" * (1 << (n - 1))
    return alt[:j] + alt[j - 1] + alt[j:-1]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n >= 5:
        # The size maximum at n=5; from n=6 the tree undercuts every such
        # shift, but the drop-list route still reaches 3T+n²+5n+5 on it.
        return (_shifted(n, 22),) if n == 5 else (_shifted(n, (1 << n) - 1),)
    return (_SIZE[n - 1],)
