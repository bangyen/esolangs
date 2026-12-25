"""Grid drawing and the stage that reads an input on it."""

from __future__ import annotations

from dataclasses import dataclass, field

#: A stage that reads an input: the two ``*`` copy a ``\\`` and a ``%`` onto the
#: second grid beside the pointer, ``-`` reads into the pointer's own cell, and
#: ``0`` compares: a match swaps onto the copied pair, which turns the beam and
#: swaps straight back, so the answers part.  They rejoin at the last row's ``*``.
STAGE = (
    "|/   \\",
    "*\\-|\\0",
    "\\   ||",
    "\\|*%/\\|\\",
    "    /",
    "/   /* /",
    "|",
)


@dataclass
class Builder:
    """Place cells on the program grid and render the result."""

    cells: dict[tuple[int, int], str] = field(default_factory=dict)

    def put(self, x: int, y: int, char: str) -> None:
        """Place ``char``, rejecting a conflicting placement."""
        previous = self.cells.setdefault((x, y), char)
        if previous != char:
            raise AssertionError(f"layout collision at {(x, y)}")

    def row(self, x: int, y: int, text: str) -> None:
        """Place ``text`` rightwards from ``(x, y)``, skipping its blanks."""
        for offset, char in enumerate(text):
            if char != " ":
                self.put(x + offset, y, char)

    def render(self) -> str:
        """Render the bounding box of the placed cells, each row to its last."""
        rows: dict[int, dict[int, str]] = {}
        for (x, y), char in self.cells.items():
            rows.setdefault(y, {})[x] = char
        west = min(x for x, _ in self.cells)
        return "\n".join(
            "".join(line.get(x, " ") for x in range(west, max(line, default=west) + 1))
            if (line := rows.get(y))
            else ""
            for y in range(min(rows), max(rows) + 1)
        )
