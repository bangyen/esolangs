"""Grid drawing and the branch stage shared by the B-tapemark layouts."""

from __future__ import annotations

from dataclasses import dataclass, field

#: The stage, row by row, with its run of ``|`` left out.  The two ``*``
#: copy a ``\`` and a ``%`` onto the blank grid beside the pointer, ``-``
#: reads the input digit into the pointer's own cell, and ``0`` compares:
#: a match swaps onto the copied pair, which turns the beam and swaps
#: straight back, so the answers leave the compare travelling in different
#: directions.  They rejoin at the last row's ``*``, which skips the arm
#: the other one turns on.
STAGE = (
    "|/    \\",
    "*\\-|\\ 0",
    "\\   | |",
    "\\|*%/ \\|\\",
    "    /",
    "/   /*  /",
    "|",
)

#: Rows one branch stage occupies, and so the stride between stages.
STAGE_ROWS = len(STAGE)

#: The narrow layout's stage: the same rows, packed into fewer columns.
NARROW_STAGE = (
    "|/   \\",
    "*\\-|\\0",
    "\\   ||",
    "\\|*%/\\|\\",
    "    /",
    "/   /* /",
    "|",
)

#: Column the run of ``|`` starts at, clear of the cells the untaken side
#: uses to rejoin.
RUN_COLUMN = 9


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

    def stage(
        self,
        x: int,
        y: int,
        weight: int,
        lines: tuple[str, ...] = STAGE,
        run_start: int | None = None,
        *,
        swap_marker: str = "new",
    ) -> None:
        """Place one input's branch, whose ``0`` side adds ``weight``.

        ``run_start`` is the run's first column (default ``x + RUN_COLUMN``).

        The beam arrives and leaves downwards, and only the ``0`` side
        crosses the run of ``|``, which is what moves the pointer.  A negative
        weight compares with a ``1``, so that side crosses it.
        """
        if weight < 0:
            weight = -weight
            lines = tuple(line.replace("0", "1") for line in lines)
        if swap_marker == "old":
            self._stage_old(x, y, weight, lines)
            return
        for offset, line in enumerate(lines):
            self.row(x, y + offset, line)
        start = x + RUN_COLUMN if run_start is None else run_start
        for offset in range(weight):
            self.put(start + offset, y + 1, "|")
        turn = start + weight
        self.put(turn, y + 1, "\\")
        self.put(turn, y + 4, "/")

    def _stage_old(self, x: int, y: int, weight: int, lines: tuple[str, ...]) -> None:
        """Place one input's branch for the ``old`` swap-marker dialect.

        Under ``old`` the match side's round trip leaves the beam on the
        compare column's next row, heading east across the very ``|``
        the other side steps south through, and the pointer two columns
        further east than the other side's own dance leaves it: the
        walk still owed is ``weight - 2``, taken as a run of ``|`` on
        that row (or, for weight under 2, as west-stepping ``|`` on
        the funnel row, clear of the other side's south crossing).
        The beam turns south past the stage's last row-3 cell and
        rejoins the shared funnel at row 4's ``/``.
        """
        for offset, line in enumerate(lines):
            self.row(x, y + offset, line)
        landing = 5 if len(lines[0]) == len(NARROW_STAGE[0]) else 6
        run = max(0, weight - 2)
        for offset in range(run):
            self.put(x + landing + 1 + offset, y + 2, "|")
        turn = x + max(landing + 3, landing + 1 + run)
        self.put(turn, y + 2, "\\")
        self.put(turn, y + 4, "/")
        if weight == 1:
            self.put(x + landing + 1, y + 4, "|")
        elif weight == 0:
            self.put(x + landing + 1, y + 4, "|")
            self.put(x + landing, y + 4, "|")

    def climb(self, y: int, depth: int) -> None:
        """Turn up at ``(0, y)`` into the ``2 * depth`` climb above the copy."""
        self.put(0, y, "\\")
        for step in range(1, 2 * depth + 1):
            self.put(0, -step, "|")
        self.put(0, -2 * depth - 1, "\\")
        self.put(-1, -2 * depth - 1, "/")

    def finish(self, y: int, depth: int) -> None:
        """Close on row ``y``: the ``/``, the printing ``+`` run and ``!``."""
        self.put(-1, y, "/")
        self.row(-depth - 1, y, "+" + "|" * (depth - 1))
        self.put(-depth - 2, y, "!")

    def render(self, *, reflect: bool = False) -> str:
        """Render the bounding box of the placed cells.

        ``reflect`` mirrors the grid top to bottom, mirrors included.  Dropping
        wholly blank rows and columns was retired: it never fired.
        """

        def axis(values: set[int], *, reverse: bool = False) -> list[int]:
            if not values:
                return []
            lo, hi = min(values), max(values)
            return list(range(hi, lo - 1, -1) if reverse else range(lo, hi + 1))

        xs = axis({x for x, _ in self.cells})
        ys = axis({y for _, y in self.cells}, reverse=reflect)
        column = {x: i for i, x in enumerate(xs)}
        # Reflecting leaves every row's length alone.  A horizontal mirror is
        # as faithful but not offered: it moves every ragged edge to the left,
        # where it is rendered.
        symbols = {"/": "\\", "\\": "/"} if reflect else {}
        rows: dict[int, dict[int, str]] = {y: {} for y in ys}
        for (x, y), char in self.cells.items():
            rows[y][column[x]] = symbols.get(char, char)
        # Each row is drawn only as far as its last cell, so cost is the
        # output's size, not its bounding box.
        lines = []
        for y in ys:
            cells = rows[y]
            line = [" "] * (max(cells, default=-1) + 1)
            for i, char in cells.items():
                line[i] = char
            lines.append("".join(line))
        return "\n".join(lines)
