"""Tubes witnesses for the exact resource bounds."""

from random import Random

from esolangs.languages.tubes.tests.formulas import workspace_attainer


def _no_cheap_pairs(n: int) -> str:
    """An eighth each of 11, 01 and 10 pairs, then random.

    Some row is all ones, and in each of the six encodings some row is all
    threes, so one row a cell ships at its widest.
    """
    eighth = 1 << (n - 3)
    rng = Random(1847)
    rest = "".join(rng.choice("01") for _ in range(5 * eighth))
    return "1" * eighth + "01" * (eighth // 2) + "10" * (eighth // 2) + rest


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
    if n >= 6:
        extra = (workspace_attainer(n),) if n <= 10 else ()
        return (*tables, _no_cheap_pairs(n), *extra)
    return tables
