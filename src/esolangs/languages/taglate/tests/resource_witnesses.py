"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _diagram_witness


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 9:
        diagram = _diagram_witness("taglate", n, 5, "resource_witness", bottom=3)
        if n in (4, 5):
            # Every eight-row leaf at 128 or more, so every value cell is
            # nine bits: the eight-row lookup's peak queue.
            return (*diagram, "00000001" * ((1 << (n - 3)) - 1) + "00000011")
        return diagram
    half = n // 2
    mask = (1 << half) - 1
    return (
        "".join(
            str(int((((row >> half) & mask) == (row & mask)) ^ bool(row >> (2 * half))))
            for row in range(1 << n)
        ),
    )
