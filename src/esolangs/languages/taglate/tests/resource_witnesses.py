"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _diagram_witness


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 9:
        return _diagram_witness("taglate", n, 5, "resource_witness", bottom=3)
    half = n // 2
    mask = (1 << half) - 1
    return (
        "".join(
            str(int((((row >> half) & mask) == (row & mask)) ^ bool(row >> (2 * half))))
            for row in range(1 << n)
        ),
    )
