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
