"""Witnesses for Lorry's resource bounds."""

from tests.support.witness_tables import parity


def resource_tables(n: int) -> tuple[str, ...]:
    """1010...1011: every input essential, a 1 first and a change at every
    index but the last, the most a table reading all its inputs allows
    (a change at every index reads only the last input).  Row 11...1
    maximises the Horner prefix.  At n = 7 a constant half complements an
    input through one more depot, the most written bits."""
    if n == 1:
        return ("10",)
    tables = ("10" * ((1 << (n - 1)) - 1) + "11",)
    return (*tables, "0" * 64 + parity(6)) if n == 7 else tables
