"""Tubes witnesses for the exact resource bounds."""

from esolangs.languages.tubes.tests.formulas import workspace_attainer


def resource_tables(n: int) -> tuple[str, ...]:
    """Maximize grid width and omit a minimum-width memory address."""
    ones = "1" * ((1 << n) - 2)
    tables = ("10" + ones, ones + "01")
    if n == 1:
        return ("00",)  # exhaustive maximum 18 (formula 27)
    if n == 5:
        # Exhaustive maximum 189 over tables with at most three zeros.
        # Workspace maximum 242 is the two-zero table [28,31].
        return (
            *tables,
            "01101111111111111111111111111111",
            "11111111111111111111111111110110",
        )
    if n == 6:
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111",
            workspace_attainer(6),
        )
    if n == 7:
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
            workspace_attainer(7),
        )
    if n == 8:
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
            workspace_attainer(8),
        )
    if n >= 9:
        extra = (workspace_attainer(n),) if n in (9, 10) else ()
        return (*tables, "01111011110" + "1" * ((1 << n) - 11), *extra)
    return tables
