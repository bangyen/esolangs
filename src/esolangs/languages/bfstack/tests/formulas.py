"""BFStack workspace terms and witness tables."""


def witness(n: int) -> str:
    """Return the single-minterm table with its one at the midpoint."""
    t = 1 << n
    return "0" * (t // 2) + "1" + "0" * (t // 2 - 1)


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Sum the guard address widths of the largest single-block decoder."""
    if n > 8:
        return {"D": 0}
    rows = 1 << n
    first = 50 + 54 * n + rows
    return {"D": sum((first + 2 * j).bit_length() for j in range(rows - 1))}
