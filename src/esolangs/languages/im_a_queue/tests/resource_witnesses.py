"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric


def resource_tables(n: int) -> tuple[str, ...]:
    """Return tables that no count of set inputs computes."""
    return asymmetric(n)
