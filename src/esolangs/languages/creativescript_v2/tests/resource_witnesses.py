"""Full-support table attaining the literal and divisor widths."""

from tests.support.witness_tables import unfoldable_or


def resource_tables(n: int) -> tuple[str, ...]:
    """Only the zero row is false; the last row selects the largest divisor.

    From n=7 OR's one run folds, so a zero a block keeps the literal whole.
    """
    return ("0" + "1" * ((1 << n) - 1), unfoldable_or(n))
