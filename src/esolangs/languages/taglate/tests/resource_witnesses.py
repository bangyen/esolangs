"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _diagram_witness


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 9:
        diagram = _diagram_witness("taglate", n, 5, "resource_witness", bottom=3)
        if n in (4, 5):
            # Every sixteen-row leaf at 2^15 or more, so every value cell is
            # sixteen bits: the sixteen-row lookup's peak queue.  Then the most
            # commands: three kept inputs with one discarded between reads
            # (212) at n = 4, the sixteen-row lookup (243) at n = 5.
            steps = "0000010111111111" if n == 4 else "00000100110101000110110110110011"
            return (*diagram, "00000001" * ((1 << (n - 3)) - 1) + "00000011", steps)
        return diagram
    half = n // 2
    mask = (1 << half) - 1
    return (
        "".join(
            str(int((((row >> half) & mask) == (row & mask)) ^ bool(row >> (2 * half))))
            for row in range(1 << n)
        ),
    )
