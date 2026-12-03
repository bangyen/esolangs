"""The widest stored row, longest index detour and four-command output exit."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Select the full first memory row, with a singleton distinguishing columns."""
    vertical = max(1, (n - 2) // 2)
    columns = 1 << (n - vertical)
    if vertical == 1 and columns > 1:
        # The second row's single 1 keeps the vertical and column inputs read.
        return ("1" * (columns + 1) + "0" * (columns - 1),)
    if vertical == 1:
        return ("10",)
    return ("1" * (columns + 1) + "0" * ((1 << n) - columns - 1),)
