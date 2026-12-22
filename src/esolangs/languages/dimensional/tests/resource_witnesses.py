"""Named witnesses for the generated resource bounds."""


def _bytes(cells: list[int]) -> str:
    """The table whose byte lookup stores ``cells``: bit a+2b+4c of each."""
    return "".join(
        str(value >> ((r >> 2) | (r & 2) | (r & 1) << 2) & 1)
        for value in cells
        for r in range(8)
    )
