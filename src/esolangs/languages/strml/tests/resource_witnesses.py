"""Named witnesses for StrML resource maxima."""

from tests.support.witness_tables import parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity: every pair below the root differs, so no subtree folds."""
    return (parity(n),)
