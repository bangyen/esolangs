"""Tables attaining the longest path in the generated fall-through chains."""


def resource_tables(n: int) -> tuple[str, ...]:
    """The first two zero bits enter the path; every remaining one costs three."""
    if n < 3:
        return ("10" if n == 1 else "1110",)
    path, left, right, spare = "01", "11", "00", "10"
    for _ in range(n - 3):
        # The two singleton parents claim both path children first.
        # Spare claims spare, so right is the unclaimed child. At the
        # bottom its 00 block prints zero in the final chain; the one
        # leaf reached from 01 therefore retains its explicit halt.
        path, left, right, spare = left + path, left * 2, path * 2, right + spare
    return (path + left + right + spare,)
