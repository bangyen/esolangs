"""Tubes witnesses for the exact resource bounds."""


def _workspace_attainer(n: int) -> str:
    """Three zeros at the cheapest distinct-offset 4-block positions.

    Zeros at table positions T-11, T-6, T-1 (memory x 10, 5, 0) sit in
    three distinct 4-blocks at level n-2 with distinct offsets, so the
    diagram does not apply; they remove the minimum 13 workspace bits.
    """
    table = ["1"] * (1 << n)
    for zero in ((1 << n) - 11, (1 << n) - 6, (1 << n) - 1):
        table[zero] = "0"
    return "".join(table)


def sparse_workspace_attainer(n: int) -> str:
    """floor(T/n) ones at 3j: all in the high-address half, not a diagram.

    From thirteen inputs a lookup ships only with at most floor(T/n) ones;
    these sit at memory x > T/2, so each cell costs n+2 bits.
    """
    table = ["0"] * (1 << n)
    for j in range((1 << n) // n):
        table[3 * j] = "1"
    return "".join(table)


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
        # Exhaustive maximum 378 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111",
            _workspace_attainer(6),
        )
    if n == 7:
        # Exhaustive maximum 762 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
            _workspace_attainer(7),
        )
    if n == 8:
        # Exhaustive maximum 1530 (6T-6).
        return (
            *tables,
            "0111101111011111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111"
            "1111111111111111111111111111111111111111111111111111111111111111",
            _workspace_attainer(8),
        )
    if n in (9, 10, 11, 12):
        # 3-zero pattern ships 6T-6 (3066, 6138, 12282, 24570). Any table
        # with at most two zeros ships its diagram (area <= 64n+56 by the
        # canvas bound, far below 6T-6), and a table with >=4 zeros ships
        # at most 6T-9 by the lookup bound, so 6T-6 is the exact maximum.
        extra = (_workspace_attainer(n),) if n in (9, 10) else ()
        return (*tables, "01111011110" + "1" * ((1 << n) - 11), *extra)
    return tables
