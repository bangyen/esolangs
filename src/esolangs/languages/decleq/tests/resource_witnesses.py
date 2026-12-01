"""Named witnesses for the generated resource bounds."""

from itertools import product

# Four-row blocks of the attaining unfolded layouts.
_SIZE_BLOCKS = (
    "628a9157",
    "b9ed61a7245483c3",
    "e4d46494c424a4b44184547444144330",
    "99498954b464a4c434d4e42414749444848858b868a8c838d8e8281878984880",
    "7e3eee5e2e8e4e65b5d5a5c515957535e55525854562b2d2a2c212927232e252"
    "22824268b8d8a8c818987838e8582888484464b4d4a4c414947434e454248440",
)


def _size_witness(n: int) -> str:
    if n >= 5:
        return "".join(f"{int(block, 16):04b}" for block in _SIZE_BLOCKS[n - 5])
    if n <= 2:
        return "".join(str(row.bit_count() % 2) for row in range(1 << n))
    if n == 3:
        return "".join(str(int(row.bit_count() == 1)) for row in range(1 << n))
    return "".join(
        str(int((not c and d if b else c == d) if a else (c ^ d if b else d)))
        for a, b, c, d in product((False, True), repeat=4)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the copy-jump and finite size witnesses."""
    # A one closing each block of 2^k gives n - 2 successive copy jumps.
    jumps = "".join("0" * (2**k - 1) + "1" for k in range(n - 1, 0, -1)) + "00"
    return (jumps, _size_witness(n)) if n <= 9 else (jumps,)
