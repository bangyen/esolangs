"""Named witnesses for the generated resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional cases in the order used for resource measurement."""
    finite = (
        ("10",),
        ("1101",),
        ("11010101", "11100110"),
        ("0111101011111010", "1110101001101111"),
        ("01111110100111011111001011000111",),
        ("1011110011000010011011001111000000101110101110000111111001001010",),
        (
            "1011001001101001000100111010001011111010001110111000111000000110"
            "0111010000101010010000100011110011011111111010001010001000101111",
        ),
    )
    tables = finite[n - 1] if 1 <= n <= len(finite) else ()
    if n == 6:
        # 322 commands: shared names run their bodies per reference, past 5T + 1.
        tables += ("1000001000110001000001001111000100000100010100000110010000011000",)
    return tables
