"""The widest stored row, longest index detour and four-command output exit."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Select the full first memory row, with a singleton distinguishing columns."""
    vertical = max(1, (n - 2) // 2)
    columns = 1 << (n - vertical)
    if vertical == 1:
        first = "1" if columns == 1 else "1" * (columns - 1) + "0"
        return (first + "0" * columns,)
    return ("1" * (columns + 1) + "0" * ((1 << n) - columns - 1),)
