"""Keep a chunk's answers as run lengths, and count the index off them.

The first inputs make a number that a strip of tests counts down, one a line, to
the chunk's text; the text writes one cell a run, and joins the other chunks'
below.  The other inputs make the index, which walks the cells and pays each run
off; the answer flips from run to run.  Inputs ignored past the last kept one
are read, and their cell cleared, before the decoder.

Cells start at -bias and stay negative, out of the final print.  A cell at -1,
-2, ... stands for a run length the code names; a run no cell stands for is
split, the parts joined by length-0 cells, at the least cost (:func:`_cells`).
The fixed code races the codes ranked for the table's own runs
(:func:`_variants`).
"""

from collections import Counter
from dataclasses import dataclass
from itertools import groupby, pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.projection import read_at
from esolangs.languages.laserfuck._layout import _render_cells
from esolangs.languages.laserfuck._reader import _LASER_INNER, _LASER_OUTER

#: The columns past a reader's ``,`` before it turns down: room for the ring two
#: rows down, whose body shares the row between with the doubling ring's.
_OUT = 19
_TURN = {1: "}", -1: "{"}


@dataclass(frozen=True)
class _Code:
    """The run length a cell at -1, -2, ... stands for; cells start at -bias."""

    lengths: tuple[int, ...]
    bias: int

    def cost(self) -> dict[int, int]:
        """Return each length's cell: a ``<`` and its steps off the bias."""
        return {
            size: abs(self.bias - 1 - at) + 1 for at, size in enumerate(self.lengths)
        }


#: The code any table may use: the commonest length at -bias, so it costs nothing.
#: Length 0 joins the runs beside it.
_FIXED = _Code((0, 6, 4, 2, 1, 3, 5, 7), 5)
#: The code sizes ranked for a table, and the shifts of the split tried.
_SIZES = (4, 5, 6, 7, 8, 10, 12)
_SHIFTS = (-2, -1, 0, 1, 2)
#: The rounds of splitting the runs and ranking the lengths by use.
_ROUNDS = 3


class _OverlapError(ValueError):
    """Two runs of a layout want the same cell."""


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
                if col < 0 or (row, col) in self.cells:
                    raise _OverlapError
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

        The doubling ring adds twice the number cell to the input's and empties
        it; the number cell is then set to 8 and, two rows down on the way back
        past ``col``, a ring takes 6 a lap off the input, the 48 of '0'.
        """
        behind = "<" if ahead == ">" else ">"
        at = self.run(row, col, _TURN[step] + "," + behind, step)
        at = self.ring(row, at, f"-{ahead}++{behind}", step)
        self.run(row, at, "+" * _LASER_OUTER, step)
        turn = col + (_OUT + 2) * step
        self.run(row, turn, "v")
        at = self.run(row + 2, turn, _TURN[-step], -step)
        at = self.ring(row + 2, at, f"-{ahead}{'-' * _LASER_INNER}{behind}", -step, -1)
        self.run(row + 2, at, f"-{ahead * 2}", -step)
        return self.run(row + 2, col + step, "#^)", -step)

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


def _cells(size: int, cost: dict[int, int]) -> list[int]:
    """Return the cells of the least cost that make a run, length-0 cells between."""
    least = [0] * (size + 1)
    last = [0] * (size + 1)
    for total in range(1, size + 1):
        # The first of the cheapest in the code's order.
        least[total], last[total] = min(
            (
                (price + (least[total - part] + cost[0] if total > part else 0), part)
                for part, price in cost.items()
                if 0 < part <= total
            ),
            key=lambda pair: pair[0],
        )
    cells: list[int] = []
    while size:
        cells += [0, last[size]] if cells else [last[size]]
        size -= last[size]
    return cells


def _runs(answers: str) -> list[int]:
    """Return the runs of a chunk, a zero ahead so every chunk starts on one."""
    return [len(list(group)) for _, group in groupby("0" + answers)]


def _text(answers: str, code: _Code) -> tuple[int, str]:
    """Return a chunk's cell count, and the text that writes them last to first."""
    cost = code.cost()
    cells = [cell for size in _runs(answers) for cell in _cells(size, cost)]
    changes = (
        _change(code.bias - 1 - code.lengths.index(size)) for size in reversed(cells)
    )
    return len(cells), "-" + "".join("<" + change for change in changes)


def _ranked(sizes: Counter[int], count: int) -> _Code:
    """Rank lengths 0..count-1 by their use, the commonest nearest the bias.

    The use is counted on the runs split by the last ranking, from 1, 2, ...
    """
    bias = count // 2 + 1
    places = [bias]
    for away in range(1, count):
        places += [at for at in (bias - away, bias + away) if 1 <= at <= count]

    def placed(ranked: list[int]) -> _Code:
        lengths = [0] * count
        for size, place in zip(ranked, places, strict=True):
            lengths[place - 1] = size
        return _Code(tuple(lengths), bias)

    ranked = [*range(1, count), 0]
    for _ in range(_ROUNDS):
        cost = placed(ranked).cost()
        used: Counter[int] = Counter()
        for size, times in sizes.items():
            for cell in _cells(size, cost):
                used[cell] += times
        ranked = sorted(range(count), key=lambda size: (-used[size], size))
    return placed(ranked)


def _chunk_inputs(kept: list[int]) -> int:
    """Return how many inputs pick the chunk.

    A chunk of 128 is as wide as the decoder; past n=12, about 2 sqrt(T).
    """
    return len(kept) - max(7, len(kept) // 2 + 1)


def _variants(table: str, kept: list[int]) -> list[tuple[_Code, int]]:
    """Return the codes and splits raced: the fixed code first, at the usual split.

    The split shifts by up to two inputs, and each split ranks a code of every
    size in :data:`_SIZES` for its runs.
    """
    usual = _chunk_inputs(kept)
    found = {(_FIXED, usual): None}
    for split in sorted(range(usual + _SHIFTS[0], usual + _SHIFTS[-1] + 1)):
        if not 1 <= split < len(kept):
            continue
        chunk = len(table) >> split
        sizes = Counter(
            size
            for at in range(0, len(table), chunk)
            for size in _runs(table[at : at + chunk])
        )
        found[_FIXED, split] = None
        for count in _SIZES:
            found[_ranked(sizes, count), split] = None
    return list(found)


def laserfuck_runs(truth_table: str, kept: list[int], n: int) -> str:
    """Look the row up in one chunk's runs; needs eight ``kept`` inputs.

    The least area over :func:`_variants`; a layout whose runs cross is dropped.
    """
    table = read_at(truth_table, kept, n)
    programs = []
    for code, split in _variants(table, kept):
        try:
            programs.append(_layout(table, kept, code, split, n))
        except _OverlapError:
            continue
    return min(programs, key=grid_rank)


def _stops(gaps: list[int]) -> list[bool]:
    """Return, last input first, whether a reader stops short of its cell."""
    return [at > 0 and gap > 0 for at, gap in enumerate(gaps)][::-1]


def _layout(table: str, kept: list[int], code: _Code, split: int, n: int) -> str:
    """Draw the program: ``split`` inputs pick the chunk, the rest index it."""
    gaps = [b - a - 1 for a, b in zip([-1, *kept[:-1]], kept, strict=True)]
    chunk = len(table) >> split
    counts, texts = zip(
        *(_text(table[at : at + chunk], code) for at in range(0, len(table), chunk)),
        strict=True,
    )
    # A text goes out from the strip and comes back a line over, even ones left.
    left, right = ((max(map(len, texts[side::2])) + 1) // 2 for side in (0, 1))
    raise_all = _change(code.bias)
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
    col = grid.run(0, col, _change(-code.bias) + ">-#v)")
    grid.run(2, col - 2, "{")
    grid.run(2, top, "^")
    # Read the chunk inputs back toward the cells, and count down the strip.
    for stop in _stops(gaps[:split]):
        col = grid.run(0, col, ">" + "+" * (not stop))
    col = max(col, strip + 14 + sum(gaps))
    row, col, step = grid.readers(0, col, 1, "<", gaps[:split])
    entry = _change(-code.bias) + ">"
    # The last reader heading left enters the strip on its own row, and a right
    # text comes back on the row above its test.  One heading right, as when an
    # input is skipped between the chunk's, drops a row first and every text
    # comes back below.
    stacked = (
        step == -1
        and col - len(entry) > strip + 3
        and not any((row, at) in grid.cells for at in range(strip + 3, col + 1))
    )
    if stacked:
        grid.run(row, col, entry, -1)
        grid.run(row, strip + 3, "v")
        row += 1
    else:
        grid.run(row, col, "v")
        row += 1
        grid.run(row, col, "{" + entry, -1)
    for i, text in enumerate(texts):
        step = 1 if i % 2 else -1
        room = right if i % 2 else left
        test = (_TURN[step] + "-" if i else "{ " if stacked else "  ") + "#v)"
        first = grid.run(row + i, strip if i % 2 else strip + 3, test, step)
        edge = grid.run(row + i, first, text[:room].ljust(room), step)
        back = -1 if stacked and i % 2 else 1
        grid.run(row + i, edge, "^" if back == -1 else "v")
        grid.run(
            row + i + back, edge, _TURN[-step] + text[room:].ljust(room) + "v", -step
        )
    row += len(texts) + (not stacked)
    grid.run(row, strip + 4, "{")
    col = grid.run(row, strip - 1, lead, -1)
    row, col, step = grid.readers(row, col, -1, ">", gaps[split:])
    if step == -1:
        # Clear the last reader's rows, as the decoder uses the two above.
        grid.run(row, col, "v")
        row += 3
        col = grid.run(row, col, "}")
    if n - 1 > kept[-1]:
        # Read the ignored inputs past the last kept one, and clear their cell.
        col = grid.ring(row, grid.run(row, col, "," * (n - 1 - kept[-1])), "-")
    _decode(grid, row, grid.run(row, col, "<++<+>>>"), code.lengths)
    return _render_cells(grid.cells)


def _decode(grid: _Grid, row: int, join: int, lengths: tuple[int, ...]) -> None:
    """Walk the index over the runs, from [answer, index, 0, run], and print.

    A run's cell counts up to zero, each count but the last correcting the
    length beside it; the length then comes off the index, one a lap.
    """
    start = "+<" + _change(lengths[0]) + ">" if lengths[0] else "+"
    col = grid.run(row, join, "}" + start)
    for before, after in pairwise(lengths):
        body = "+<" + _change(after - before) + ">"
        grid.run(row + 1, col + 1, "}" + body + "^")
        col = grid.run(row, col, "#v)" + " " * (len(body) - 1) + "}")
    grid.run(row, col, "^")
    grid.run(row - 1, col, "{<<{>  #^)", -1)
    # The index out, the answer is in place: hide the cells beside it.
    grid.run(row - 2, col - 8, "}-<-#v)->" + "-" * max(lengths) + ">-x")
    # Pass the index on, and leave its cell one less the last answer.
    col = grid.ring(row - 1, grid.run(row - 1, col - 10, "<", -1), "->+<", -1, -1)
    col = grid.ring(row - 1, grid.run(row - 1, col, "+<", -1), "->-<", -1, -1)
    grid.run(row - 1, col, "->>>>", -1)
    grid.run(row - 1, join, "v")
