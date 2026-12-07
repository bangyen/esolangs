"""Tubes witnesses for the exact resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Maximize grid width and omit a minimum-width memory address."""
    ones = "1" * ((1 << n) - 2)
    tables = ("10" + ones, ones + "01")
    if n == 1:
        return ("00",)  # exhaustive maximum 18 (formula 27)
    if n == 5:
        # Exhaustive maximum 189 over tables with at most three zeros.
        return (*tables, "01101111111111111111111111111111")
    if n == 6:
        # Exhaustive maximum 378 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111",
        )
    if n == 7:
        # Exhaustive maximum 762 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
        )
    if n == 8:
        # Exhaustive maximum 1530 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
        )
    return tables
