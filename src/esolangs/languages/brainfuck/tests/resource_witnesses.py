"""Witnesses for brainfuck's resource bounds."""

from tests.support.witness_tables import indexed_octets


def _size_table(n: int) -> str:
    """Balance the four pairs, so no coding of them is cheaper than another."""
    if n <= 4:
        return ("10", "0111", "10001001", "0001000001101011")[n - 1]
    if n < 9:
        pairs = ("00", "01", "11", "10")
        return "".join(
            pairs[(i ^ (i >> 2) ^ (i >> 4) ^ (i >> 6)) & 3] for i in range(1 << (n - 1))
        )
    return "".join(f"{x:08b}" for x in indexed_octets(n))


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the size witness and those attaining the runtime bounds."""
    size = _size_table(n)
    if n < 3:
        return (size,) if n == 1 else (size, "1001", "1110")
    # Every table at n = 3: 01101101 reaches 229,577 commands and 548 bits.
    extra = ("01101101",) if n == 3 else ()
    # Rows left out at the start make an index wrap round.
    return *extra, size, "0" * (1 << n - 2) + size[1 << n - 2 :]


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Above the original eight-input corpus only source size needs a witness."""
    return (_size_table(n),) if n > 8 else None
