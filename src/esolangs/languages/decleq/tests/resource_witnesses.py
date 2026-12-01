"""Named witnesses for the generated resource bounds."""

from itertools import product


def _size_witness(n: int) -> str:
    if n == 5:
        # Four-row blocks in reverse traversal order, pricing wide copy targets.
        return "".join(f"{block:04b}" for block in (6, 2, 8, 10, 9, 1, 5, 7))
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
    return (jumps, _size_witness(n)) if n <= 5 else (jumps,)
