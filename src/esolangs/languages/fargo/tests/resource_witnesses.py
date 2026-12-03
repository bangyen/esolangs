"""Named witnesses for the generated resource bounds."""

from random import Random

from esolangs.generation.anf import anf_coefficients


def _paired_masks(n: int) -> str:
    """Distinct unequal pairs of nonconstant ANF blocks, uniform on either side."""
    rows = 16
    blocks = (1 << n) // rows
    while blocks // 2 > (1 << (rows - 2)) * ((1 << (rows - 2)) - 1):
        rows *= 2
        blocks //= 2
    count = min(1 << (rows - 2), blocks // 2)

    def mask(index: int) -> str:
        value = (1 << (rows - 1)) | ((index % count) << 1)
        return f"{value:0{rows}b}"[::-1]

    coefficients = "".join(
        mask(i) + mask(i + 1 + i // count) for i in range(blocks // 2)
    )
    # The Boolean Möbius transform is its own inverse.
    return bytes(48 + bit for bit in anf_coefficients(coefficients)).decode()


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
    if 8 <= n < 16:
        return (format(Random(1847).getrandbits(1 << n), f"0{1 << n}b"),)
    if n >= 16:
        return (_paired_masks(n),)
    return tables
