"""Witnesses for brainfuck's exact resource bounds."""

from tests.support.witness_tables import indexed_octets


def _size_table(n: int) -> str:
    if n <= 3:
        return ("10", "1001", "10010111")[n - 1]
    if n < 8:
        # End each four-row word in 01 or 10. Add four units to the
        # first pairs to offset the inverse decoder's eight extra moves.
        words = [((i ^ (i >> 3)) & 7) for i in range(1 << (n - 2))]
        words = [4 * (rank // 2) + 1 + rank % 2 for rank in words]
        delta = 3 * (1 << n) // 4 + 4 - sum((x >> 2) + (x % 4) for x in words)
        for i, x in enumerate(words):
            step = min(3 - (x >> 2), delta)
            words[i] += 4 * step
            delta -= step
        return "".join(f"{x:04b}" for x in words)
    blocks = indexed_octets(n)
    # Changing 00101101 to 11111101 adds 2+1+1 to the code sum.
    blocks[0] |= 0b11010000
    return "".join(f"{x:08b}" for x in blocks)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the size witness and the OR attaining both runtime bounds."""
    size = _size_table(n)
    return ("0" + "1" * ((1 << n) - 1), size) if n >= 3 else (size,)


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Above the original eight-input corpus only source size needs a witness."""
    return (_size_table(n),) if n > 8 else None
