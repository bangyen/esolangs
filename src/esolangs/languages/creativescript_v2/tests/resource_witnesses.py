"""Full-support table attaining the literal and divisor widths."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Only the zero row is false; the last row selects the largest divisor."""
    return ("0" + "1" * ((1 << n) - 1),)
