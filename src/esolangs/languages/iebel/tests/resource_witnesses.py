"""IEBEL path and emitted-size witnesses."""

from esolangs.generation.decision import saturated_residual_levels


def numbered_blocks(n: int) -> tuple[str, int]:
    """Pack distinct w-bit words in order; return the table and word count."""
    height = saturated_residual_levels(n)
    if height + (1 << height) < n:
        height += 1
    width = 1 << height
    count = 1 << (n - height)
    return "".join(f"{i:0{width}b}" for i in range(count)), count


def resource_tables(n: int) -> tuple[str, ...]:
    """The first two zero bits enter the path; every remaining one costs three."""
    if n < 3:
        return ("10",) if n == 1 else ("1110", "0110")
    path, left, right, spare = "01", "11", "00", "10"
    for _ in range(n - 3):
        # The two singleton parents claim both path children first.
        # Spare claims spare, so right is the unclaimed child. At the
        # bottom its 00 block prints zero in the final chain; the one
        # leaf reached from 01 therefore retains its explicit halt.
        path, left, right, spare = left + path, left * 2, path * 2, right + spare
    tables = (path + left + right + spare,)
    if n == 3:
        return (*tables, "00110110")
    if n == 4:
        # The four distinct nibbles give a 208-character chain layout.
        return (*tables, "0001101101111101")
    return (*tables, numbered_blocks(n)[0])
