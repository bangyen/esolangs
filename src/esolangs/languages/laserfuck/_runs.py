"""Keep a chunk's answers as run lengths, and count the index off them.

The first inputs make a number that a strip of tests counts down, one a line, to
the chunk's text; the text writes one cell a run, and joins the other chunks'
below.  The other inputs make the index, which walks the cells and pays each run
off; the answer flips from run to run.

Cells start at -_BIAS and stay negative, out of the final print.
"""

from itertools import groupby, pairwise

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.laserfuck._reader import _LASER_BIAS

#: The run length a cell at -1, -2, ... stands for: the commonest at -_BIAS, so
#: it costs nothing.  Length 0 joins the runs beside it.
_LENGTHS = (0, 6, 4, 2, 1, 3, 5, 7)
_BIAS = 1 + _LENGTHS.index(1)
#: The dashes a reader spends on its way out; the rest go on its way back.
_OUT = 30
_TURN = {1: "}", -1: "{"}


def _change(amount: int) -> str:
    """Raise a cell by ``amount``, or lower it."""
    return "+" * amount if amount > 0 else "-" * -amount


class _Grid:
    """A grid drawn in runs of text, each along its beam's heading."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def run(self, row: int, col: int, text: str, step: int = 1) -> int:
        """Write ``text``, blanks left alone, and return the next column."""
        for char in text:
            if char != " ":
                assert col >= 0
                assert (row, col) not in self.cells
                self.cells[row, col] = char
            col += step
        return col

    def ring(self, row: int, col: int, body: str, step: int = 1, side: int = 1) -> int:
        """Run ``body`` while the cell is nonzero, on the next row to ``side``."""
        away, home = "v^" if side == 1 else "^v"
        gap = " " * (len(body) - 1)
        end = self.run(row, col, f"{_TURN[step]}{gap}#{away})", step)
        self.run(row + side, end - 2 * step, _TURN[-step] + body + home, -step)
        return end

    def reader(self, row: int, col: int, step: int, ahead: str) -> int:
        """Double a number and add an input, cell by cell, while the next is nonzero.

        Heads out along ``row`` and back two rows down, past ``col``.
        """
        behind = "<" if ahead == ">" else ">"
        end = self.run(row, col, _TURN[step] + "," + "-" * _OUT, step)
        self.run(row, end, "v")
        rest = "-" * (_LASER_BIAS - _OUT)
        at = self.run(row + 2, end, _TURN[-step] + rest + behind, -step)
        at = self.ring(row + 2, at, f"-{ahead}++{behind}", -step, -1)
        return self.run(row + 2, at, f"-{ahead * 2}#^)", -step)

    def readers(
        self, row: int, col: int, step: int, ahead: str, gaps: list[int]
    ) -> tuple[int, int, int]:
        """Read inputs, one reader for each stretch with none to skip inside.

        Returns the row, column and heading the beam leaves with.
        """
        for i, skip in enumerate(gap for at, gap in enumerate(gaps) if gap or not at):
            if i:
                self.run(row, col, "v")
                row += 1
                col = self.run(row, col, _TURN[step], step)
            col = self.reader(row, self.run(row, col, "," * skip, step), step, ahead)
            row, step = row + 2, -step
        return row, col, step

    def render(self) -> str:
        rows: dict[int, dict[int, str]] = {}
        for (row, col), char in self.cells.items():
            rows.setdefault(row, {})[col] = char
        return "\n".join(
            "".join(rows[row].get(col, " ") for col in range(max(rows[row]) + 1))
            for row in range(len(rows))
        )


def _text(answers: str) -> tuple[int, str]:
    """Return a chunk's run count, and the text that writes them last to first.

    A zero ahead of the answers lets every chunk start on the same one.
    """
    cells = []
    for _, group in groupby("0" + answers):
        size = len(list(group))
        cells += [7, 0] * ((size - 1) // 7) + [(size - 1) % 7 + 1]
    changes = (_change(_BIAS - 1 - _LENGTHS.index(size)) for size in reversed(cells))
    return len(cells), "-" + "".join("<" + change for change in changes)


def _stops(gaps: list[int]) -> list[bool]:
    """Return, last input first, whether a reader stops short of its cell."""
    return [at > 0 and gap > 0 for at, gap in enumerate(gaps)][::-1]


def laserfuck_runs(truth_table: str, n: int) -> str:
    """Look the row up in one chunk's runs; needs eight essential inputs."""
    kept = essential_inputs(truth_table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept[:-1]], kept, strict=True)]
    table = read_at(truth_table, kept, n)
    # A chunk of 128 is as wide as the decoder; past n=12, about 2 sqrt(T).
    split = len(kept) - max(7, len(kept) // 2 + 1)
    chunk = len(table) >> split
    counts, texts = zip(
        *(_text(table[at : at + chunk]) for at in range(0, len(table), chunk)),
        strict=True,
    )
    # A text goes out from the strip and comes back a line lower, even ones left.
    left, right = ((max(map(len, texts[side::2])) + 1) // 2 for side in (0, 1))
    raise_all = _change(_BIAS)
    lead = "{<" + raise_all
    for stop in _stops(gaps[split:]):
        lead += "<" + raise_all * stop
    lead += "<" + raise_all + ">"
    strip = max(left + 2, len(lead) + _OUT + 3) + sum(gaps)
    grid = _Grid()
    for row, line in enumerate((" }}}", "|o^", " _")):
        grid.run(row, 0, line)

    # Bias a cell for every run and every input of the index, by a hopping count.
    need = max(counts) + len(kept) - split + 3
    many, each = min(((k, -(-need // k)) for k in range(1, need + 1)), key=sum)
    col = grid.ring(0, grid.run(0, 4, "+" * many), "->" + "+" * each + "<")
    top = grid.run(0, col, "->")
    col = grid.ring(0, grid.run(0, top, "}"), "->+<")
    col = grid.run(0, col, _change(-_BIAS) + ">-#v)")
    grid.run(2, col - 2, "{")
    grid.run(2, top, "^")
    # Read the chunk inputs back toward the cells, and count down the strip.
    for stop in _stops(gaps[:split]):
        col = grid.run(0, col, ">" + "+" * (not stop))
    col = max(col, strip + 14 + sum(gaps))
    row, col, _ = grid.readers(0, col, 1, "<", gaps[:split])
    grid.run(row, col, "v")
    row += 1
    grid.run(row, col, "{" + _change(-_BIAS) + ">", -1)
    for i, text in enumerate(texts):
        step = 1 if i % 2 else -1
        room = right if i % 2 else left
        test = (_TURN[step] + "-" if i else "  ") + "#v)"
        first = grid.run(row, strip if i % 2 else strip + 3, test, step)
        edge = grid.run(row, first, text[:room].ljust(room), step)
        grid.run(row, edge, "v")
        row += 1
        grid.run(row, edge, _TURN[-step] + text[room:].ljust(room) + "v", -step)
    row += 1
    grid.run(row, strip + 4, "{")
    col = grid.run(row, strip - 1, lead, -1)
    row, col, step = grid.readers(row, col, -1, ">", gaps[split:])
    if step == -1:
        # Clear the last reader's rows, as the decoder uses the two above.
        grid.run(row, col, "v")
        row += 3
        col = grid.run(row, col, "}")
    _decode(grid, row, grid.run(row, col, "<++<+>>>"))
    return grid.render()


def _decode(grid: _Grid, row: int, join: int) -> None:
    """Walk the index over the runs, from [answer, index, 0, run], and print.

    A run's cell counts up to zero, each count but the last correcting the
    length beside it; the length then comes off the index, one a lap.
    """
    col = grid.run(row, join, "}" + "+" * (_LENGTHS[0] + 1))
    for before, after in pairwise(_LENGTHS):
        body = "+<" + _change(after - before) + ">"
        grid.run(row + 1, col + 1, "}" + body + "^")
        col = grid.run(row, col, "#v)" + " " * (len(body) - 1) + "}")
    grid.run(row, col, "^")
    grid.run(row - 1, col, "{<<{>  #^)", -1)
    # The index out, the answer is in place: hide the cells beside it.
    grid.run(row - 2, col - 8, "}-<-#v)->" + "-" * max(_LENGTHS) + ">-x")
    # Pass the index on, and leave its cell one less the last answer.
    col = grid.ring(row - 1, grid.run(row - 1, col - 10, "<", -1), "->+<", -1, -1)
    col = grid.ring(row - 1, grid.run(row - 1, col, "+<", -1), "->-<", -1, -1)
    grid.run(row - 1, col, "->>>>", -1)
    grid.run(row - 1, join, "v")
