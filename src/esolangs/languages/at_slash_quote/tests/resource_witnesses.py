"""Named witnesses for the three walks' resource bounds."""

from tests.support.witness_tables import dense, parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a symmetric, a generic and a steered constant-half table."""
    if n == 1:
        return ("01", "10")
    return parity(n), dense(n), "0" * (1 << (n - 1)) + dense(n - 1)
