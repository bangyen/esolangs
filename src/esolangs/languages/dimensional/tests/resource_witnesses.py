"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _dimensional_worst


def _bytes(cells: list[int]) -> str:
    """The table whose byte lookup stores ``cells``: bit a+2b+4c of each."""
    return "".join(
        str(value >> ((r >> 2) | (r & 2) | (r & 1) << 2) & 1)
        for value in cells
        for r in range(8)
    )


def _decode_worst(n: int) -> str:
    """Byte 127, then 0x5A, the last 255: its row 111 halves 255 seven times.

    Attains the byte lookup's execution maximum 11T/8-4n+4598.  With 255s
    for filler the complement paints a single run and the byte lookup loses.
    """
    return _bytes([127] + [0x5A] * ((1 << n) // 8 - 2) + [255])


def _guarded_worst(n: int) -> str:
    """Odd entries 1, even entry 2j the parity of the pair index j.

    Every byte is nonzero and all n inputs are essential, so it attains
    the scaling maximum T/2+20n+33 through n = 10.
    """
    return "".join(
        "1" if i % 2 else str((i // 2).bit_count() % 2) for i in range(1 << n)
    )


def _chain_worst(n: int) -> str:
    """Every nonzero byte in turn, so a chain clears every dimension.

    Attains the guarded lookup's scaling maximum from n = 11.
    """
    return _bytes([1 + i % 255 for i in range((1 << n) // 8)])


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = (_dimensional_worst(n), _decode_worst(n)) if n >= 4 else ()
    if 3 <= n <= 18:
        tables += (_guarded_worst(n) if n <= 10 else _chain_worst(n),)
    if n in (3, 4, 5):
        # 255s, then byte 247: the workspace maximum, 115, 145 and 187 bits.
        tables += (_bytes([255] * ((1 << n) // 8 - 1) + [247]),)
    return tables
