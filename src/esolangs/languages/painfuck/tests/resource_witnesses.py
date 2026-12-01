"""Named witnesses for the generated resource bounds."""

from itertools import permutations

_SIZE_WITNESSES = {
    5: "01000110011010000110100101101011",
    6: "1110011001100010011010110110100001100100011101100001011010010110",
    7: (
        "1110100111001001100110101001110100101001010110010110100100011001"
        "1001000010011111011110011000100110010011000010011011100101001001"
    ),
    8: (
        "0010000110000110011010001011011000010100101101000001011100011000"
        "0010010001101011001010111000010001001011010010000100001010010111"
        "0001001001110110001001111001100010000001011100010111100101110010"
        "0110100110001001011001111011001010111001010000011001011010011011"
    ),
}


# 1 xor parity, the last input ignored at even n: the longest loop sums.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 4:
        blocks = (f"{value:04b}" for value in range(1, 15))
        banks = tuple(a + b + b + a for a, b in permutations(blocks, 2))
    else:
        banks = ()
    return (
        *banks,
        *((_SIZE_WITNESSES[n],) if n in _SIZE_WITNESSES else ()),
        *(("1001011110010110",) if n == 4 else ()),
        *(("1011",) if n == 2 else ("11101001",) if n == 3 else ()),
        "".join(str((1 + (r >> 1 - n % 2).bit_count()) % 2) for r in range(1 << n)),
    )
