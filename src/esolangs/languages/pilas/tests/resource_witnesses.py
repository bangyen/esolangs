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
        tables += ("11111001",)  # exhaustive maximum 84, the lookup's
    if n == 4:
        tables += ("1111111111111001",)  # exhaustive maximum 108, the lookup's
    if n >= 5:
        # A dense table without symmetry ships the lookup.
        tables += (_dense(n),)
    return tables


def _dense(n: int) -> str:
    """Bit 13 of a multiplicative hash of the row."""
    return "".join(str((row * 0x9E3779B1 >> 13) & 1) for row in range(1 << n))
