"""Named witnesses for Pilas resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Join the two longest leaf pairs in both orders at each level."""
    first, second = "10", "11"
    for _ in range(n - 1):
        first, second = first + second, second + first
    tables = (first, "1100" + first[4:]) if n >= 2 else (first,)
    if n == 2:
        tables += ("1000",)  # exhaustive maximum 53 (formula 58)
    if n == 3:
        tables += ("00100111",)  # exhaustive maximum 97 (formula 138)
    if n == 4:
        tables += ("0000100010100111",)  # exhaustive maximum 147 (formula 298)
    return tables
