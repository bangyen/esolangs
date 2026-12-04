"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _morse

# Symmetric profiles (output by set count) whose let-bound program takes the
# most rewrites, then the most workspace, over every symmetric table.
_SLOWEST_COUNTED = {
    5: ("101010",),
    6: ("1101010",),
    7: ("10110100", "10010100"),
}


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = (_morse("1000", "1011", n),) if n >= 2 else ()
    counted = tuple(
        "".join(profile[row.bit_count()] for row in range(1 << n))
        for profile in _SLOWEST_COUNTED.get(n, ())
    )
    return tables + counted
