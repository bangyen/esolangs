"""Wire layouts shared by the Circuit Diagram generators."""

from bisect import bisect_left, insort
from collections.abc import Sequence

from .counted import CountedTable
from .folded_table import FoldedTable
from .split import SplitTable
from .summed import SummedTable

#: What a horizontal run leaves: ``-``, or ``=`` over a vertical one.
_CROSSED = bytes.maketrans(b" |", b"-=")


class _Layout:
    """Wire segments and glyphs, rendered to characters only at the end.

    Segments carry their signal so the renderer can tell a crossing (two
    different signals, drawn ``=``) from a collision (two segments of
    different signals running the same way through one cell, which would
    merge them).

    A run is stored as one interval: unrestricted shared folds make per-cell
    tables quadratic in time and memory (n=9 held ~20M dict entries; n=10
    would not fit).  H builders use separate cell guards with a linear
    wire-length bound, then seal to these intervals.  Collision checks
    compare intervals and the renderer paints them by slice assignment.
    """

    def __init__(self) -> None:
        """Start an empty layout."""
        # Runs are half-open interior intervals keyed by the fixed axis:
        # row -> [(x0, x1, signal)] and column -> [(y0, y1, signal)].
        self.prefix = ""
        self.horizontal: dict[int, list[tuple[int, int, int]]] = {}
        self.vertical: dict[int, list[tuple[int, int, int]]] = {}
        self.junctions: dict[tuple[int, int], int] = {}
        self.glyphs: dict[tuple[int, int], str] = {}
        # Glyph coordinates indexed both ways, for the run/glyph checks.
        self._glyph_rows: dict[int, list[int]] = {}
        self._glyph_cols: dict[int, list[int]] = {}

    def input_port(self, row: int, column: int, signal: int) -> None:
        """Draw an input's ``-`` port at the left edge, wired to ``column``."""
        self.glyph(0, row, "-")
        self.junction(column, row, signal)
        self.run_horizontal(0, column, row, signal)

    def glyph(self, x: int, y: int, char: str) -> None:
        """Place a literal character (a gate, an input dash, an output)."""
        self._check_free(x, y)
        self.glyphs[(x, y)] = char
        insort(self._glyph_rows.setdefault(y, []), x)
        insort(self._glyph_cols.setdefault(x, []), y)

    def junction(self, x: int, y: int, signal: int) -> None:
        """Place a ``.`` carrying ``signal``."""
        existing = self.junctions.get((x, y))
        if existing is not None and existing != signal:
            raise AssertionError(f"junctions of two signals meet at ({x}, {y})")
        self._check_free(x, y)
        self.junctions[(x, y)] = signal

    def run_horizontal(self, x0: int, x1: int, y: int, signal: int) -> None:
        """Record a horizontal run between two junctions, exclusive."""
        lo, hi = min(x0, x1) + 1, max(x0, x1)
        if lo >= hi:
            return
        hit = self._clash(
            self.horizontal.get(y), self._glyph_rows.get(y), lo, hi, signal
        )
        if hit is not None:
            x, wire = hit
            if wire:
                raise AssertionError(f"two signals run horizontal through ({x}, {y})")
            raise AssertionError(f"wire crosses glyph at ({x}, {y})")
        self._record(self.horizontal.setdefault(y, []), (lo, hi, signal))

    def run_vertical(self, x: int, y0: int, y1: int, signal: int) -> None:
        """Record a vertical run between two junctions, exclusive."""
        lo, hi = min(y0, y1) + 1, max(y0, y1)
        if lo >= hi:
            return
        hit = self._clash(self.vertical.get(x), self._glyph_cols.get(x), lo, hi, signal)
        if hit is not None:
            y, wire = hit
            if wire:
                raise AssertionError(f"two signals run vertical through ({x}, {y})")
            raise AssertionError(f"wire crosses glyph at ({x}, {y})")
        self._record(self.vertical.setdefault(x, []), (lo, hi, signal))

    @staticmethod
    def _record(runs: list[tuple[int, int, int]], run: tuple[int, int, int]) -> None:
        """Insert an interval, taking O(1) for the builder's ordered runs."""
        if runs and runs[-1][2] == run[2] and runs[-1][0] <= run[0] <= runs[-1][1]:
            a, b, signal = runs[-1]
            runs[-1] = (min(a, run[0]), max(b, run[1]), signal)
            return
        if not runs or runs[-1] <= run:
            runs.append(run)
        else:
            # Shared returns can arrive before earlier segments. Coalesce
            # only touching intervals: a disjoint return must leave its gap.
            start, end, signal = run
            index = bisect_left(runs, run)
            if index and runs[index - 1][2] == signal and runs[index - 1][1] >= start:
                index -= 1
                start = runs[index][0]
                end = max(end, runs[index][1])
            stop = index
            while stop < len(runs):
                left, right, owner = runs[stop]
                if left > end or owner != signal:
                    break
                end = max(end, right)
                stop += 1
            runs[index:stop] = [(start, end, signal)]

    @staticmethod
    def _clash(
        runs: list[tuple[int, int, int]] | None,
        glyph_line: list[int] | None,
        lo: int,
        hi: int,
        signal: int,
    ) -> tuple[int, bool] | None:
        """First cell of ``[lo, hi)`` claimed against ``signal``, if any.

        Returns the offending coordinate along the run's axis and whether
        the clash is another signal's wire (``True``) or a glyph.
        """
        hit: tuple[int, bool] | None = None
        ordered = runs or []
        index = max(0, bisect_left(ordered, (lo, -1, -1)) - 1)
        while index < len(ordered):
            a, b, s = ordered[index]
            if a >= hi:
                break
            if s != signal and lo < b:
                at = max(lo, a)
                if hit is None or at < hit[0]:
                    hit = (at, True)
            index += 1
        glyphs = glyph_line or []
        index = bisect_left(glyphs, lo)
        while index < len(glyphs):
            g = glyphs[index]
            if g >= hi:
                break
            if hit is None or g < hit[0]:
                hit = (g, False)
            index += 1
        return hit

    def _check_free(self, x: int, y: int) -> None:
        """Reject placing a glyph or junction over a wire or another glyph."""
        if (x, y) in self.glyphs:
            raise AssertionError(f"two glyphs at ({x}, {y})")
        if self._covered(self.horizontal.get(y), x) or self._covered(
            self.vertical.get(x), y
        ):
            raise AssertionError(f"glyph at ({x}, {y}) lands on a wire")

    @staticmethod
    def _covered(runs: list[tuple[int, int, int]] | None, point: int) -> bool:
        """Whether a sorted interval line covers ``point``."""
        if not runs:
            return False
        index = bisect_left(runs, (point + 1, -1, -1)) - 1
        return index >= 0 and runs[index][0] <= point < runs[index][1]

    def _check_junction_spacing(self) -> None:
        """Reject two signals' junctions resting within one cell.

        A ``.`` connects to all eight of its neighbours, so two junctions
        carrying different signals that end up adjacent -- diagonally
        included -- merge into a single wiring.  Checking it here catches
        the whole class at once, rather than relying on the spacing
        constants to be large enough in every case.
        """
        for (x, y), signal in self.junctions.items():
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    other = self.junctions.get((x + dx, y + dy))
                    if other is not None and other != signal:
                        raise AssertionError(
                            f"junctions of different signals touch at "
                            f"({x}, {y}) and ({x + dx}, {y + dy})",
                        )

    def bounds(self) -> tuple[int, int]:
        """Return occupied height and width without painting the grid."""
        height = max(
            [y + 1 for y in self.horizontal]
            + [b for runs in self.vertical.values() for _, b, _ in runs]
            + [y + 1 for _, y in self.junctions]
            + [y + 1 for _, y in self.glyphs],
            default=0,
        )
        width = max(
            [x + 1 for x in self.vertical]
            + [b for runs in self.horizontal.values() for _, b, _ in runs]
            + [x + 1 for x, _ in self.junctions]
            + [x + 1 for x, _ in self.glyphs],
            default=0,
        )
        return height, width

    def render(self) -> str:
        """Return the layout as text, deriving each cell from its coverage.

        Cell priority is glyph, junction ``.``, then wires: a horizontal and
        a vertical sharing a cell is a crossover ``=`` (the spec connects
        "opposite wires" across it), either alone is ``-`` or ``|``.  Rows
        are cut at their last occupied cell.
        """
        self._check_junction_spacing()

        height, _ = self.bounds()
        if height == 0:
            return ""  # pragma: no cover - every table lays a wire

        # Size rows before painting so sparse drawings allocate only their
        # emitted cells. Feature maps need no second per-row representation.
        last = [-1] * height
        opens: dict[int, list[int]] = {}
        closes: dict[int, list[int]] = {}
        for x in sorted(self.vertical):
            for a, b, _ in self.vertical[x]:
                last[a:b] = [x] * (b - a)
                opens.setdefault(a, []).append(x)
                closes.setdefault(b, []).append(x)
        for y, runs in self.horizontal.items():
            last[y] = max(last[y], max(b for _, b, _ in runs) - 1)
        for points in (self.junctions, self.glyphs):
            for x, y in points:
                last[y] = max(last[y], x)
        # The bars crossing a row change only where a vertical run ends.
        bars = bytearray(b" " * (max(last) + 1))
        rows = []
        for y, edge in enumerate(last):
            for x in closes.get(y, ()):
                bars[x] = ord(" ")
            for x in opens.get(y, ()):
                bars[x] = ord("|")
            rows.append(bars[: edge + 1])
        for y, runs in self.horizontal.items():
            for a, b, _ in runs:
                rows[y][a:b] = rows[y][a:b].translate(_CROSSED)
        for x, y in self.junctions:
            rows[y][x] = ord(".")
        for (x, y), char in self.glyphs.items():
            rows[y][x] = ord(char)
        return self.prefix + "\n".join(row.decode("ascii") for row in rows)


def _layout_area(
    layout: _Layout | FoldedTable | CountedTable | SummedTable | SplitTable,
) -> int:
    """Return the bounding-box area, the model-selection metric."""
    height, width = layout.bounds()
    if layout.prefix:
        height += layout.prefix.count("\n")
        width = max(width, *map(len, layout.prefix.splitlines()))
    return height * width


def _resolve_order(
    order: Sequence[int] | None, n: int, ports: int | None, what: str
) -> tuple[list[int], int]:
    """Default the read order and port count, refusing a bad order.

    The order must be ``n`` distinct ports below ``ports``.
    """
    order = list(range(n)) if order is None else list(order)
    ports = n if ports is None else ports
    if (
        len(order) != n
        or len(set(order)) != n
        or any(index < 0 or index >= ports for index in order)
    ):
        raise ValueError(f"{what} input order must name distinct original ports")
    return order, ports
