"""Cells drawn in any order, and the functions their rows define."""


class _Canvas:
    """Cells drawn in any order, rendered as rows."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def put(self, row: int, col: int, text: str) -> None:
        """Draw ``text`` from a cell on, its spaces left as they are."""
        for at, char in enumerate(text, col):
            if char != " ":
                self.cells[row, at] = char

    def run(self, row: int, start: int, stop: int) -> None:
        """Draw a dash on each cell of ``[start, stop)`` still empty."""
        for col in range(start, stop):
            self.cells.setdefault((row, col), "-")

    def lines(self) -> list[str]:
        cells = sorted(self.cells.items())
        top, end = cells[0][0][0], cells[-1][0][0]
        rows = [""] * (end - top + 1)
        for (row, col), char in cells:
            rows[row - top] = rows[row - top].ljust(col) + char
        return rows


def _define(name: str, *body: str) -> list[str]:
    return ["{" + name, *body, "}"]
