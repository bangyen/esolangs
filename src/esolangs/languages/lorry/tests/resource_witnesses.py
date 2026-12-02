"""Witnesses for Lorry's resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """1010...1011: every input essential, a 1 first and a change at every
    index but the last, the most a table reading all its inputs allows
    (a change at every index reads only the last input).  Row 11...1
    maximises the Horner prefix."""
    if n == 1:
        return ("10",)
    return ("10" * ((1 << (n - 1)) - 1) + "11",)
