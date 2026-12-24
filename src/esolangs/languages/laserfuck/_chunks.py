"""Keep a chunk of answers on the tape, one grid row rewriting it for the next.

Two counters sit either side of the cells.  Each grid row crosses them, turning
the last chunk into its own, and at the far counter the beam turns back for the
next row only while that counter lasts.  Each row takes one off the counter it
leaves, so the two hold half the chunk index each.

A cell holds two answers as a depth below zero, modulo four, so that every cell
but the picked one stays negative and out of the final print.
"""

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.two_counters import TOP_LEVEL, levels
from esolangs.languages.laserfuck._reader import _LASER_BIAS

#: A pair's depth modulo four.  A last input of 0 takes one off, leaving 2 or 3
#: modulo four for an answer of one.
_DEPTH = {"00": 1, "01": 2, "11": 3, "10": 0}
_MIRROR = str.maketrans("{}", "}{")
#: Leave a digit as -1 for zero or 0 for one.
_READ = "," + "-" * (_LASER_BIAS + 1)


def chunk_splits(inputs: int) -> tuple[int, ...]:
    """Return the chunk inputs to try: near-square grids are the smallest."""
    return tuple(sorted({(inputs - 1) // 2, inputs // 2}))


class _Beam:
    """The beam's place on a grid of fixed width, snaking down it."""

    def __init__(self, width: int) -> None:
        self.width = width
        self.grid: dict[tuple[int, int], str] = {}
        for row, line in enumerate((" }}}", "|o^", " _")):
            for col, char in enumerate(line):
                if char != " ":
                    self.grid[row, col] = char
        self.row, self.col, self.step, self.low = 0, 4, 1, 2

    def put(self, row: int, col: int, text: str, step: int = 1) -> None:
        """Write ``text`` from a cell on, blanks left alone."""
        for char in text:
            if char != " ":
                assert 0 <= col < self.width
                assert (row, col) not in self.grid
                self.grid[row, col] = char
            col += step

    def turn(self) -> None:
        """Drop past the lowest row in use, at the edge, and head back."""
        edge = self.width - 1 if self.step == 1 else 0
        self.put(self.row, edge, "v")
        self.row = self.low = self.low + 1
        self.step = -self.step
        self.put(self.row, edge, "}" if self.step == 1 else "{")
        self.col = edge + self.step

    def fit(self, columns: int) -> None:
        """Turn until ``columns`` are free ahead, the edge kept for a turn."""
        while (self.width - 1 - self.col if self.step == 1 else self.col) < columns:
            self.turn()

    def face_right(self, limit: int) -> None:
        """Head right at or before column ``limit``."""
        if self.step == -1:
            self.turn()
        if self.col > limit:
            self.turn()
            self.turn()

    def text(self, ops: str) -> None:
        """Run ``ops``, folded at the edges."""
        for char in ops:
            self.fit(1)
            self.grid[self.row, self.col] = char
            self.col += self.step

    def block(self, rows: list[str]) -> None:
        """Place rows entered heading right on the first, mirrored if need be."""
        columns = max(map(len, rows))
        self.fit(columns)
        for drop, line in enumerate(rows):
            text = line if self.step == 1 else line.translate(_MIRROR)
            self.put(self.row + drop, self.col, text, self.step)
        self.col += self.step * columns
        self.low = max(self.low, self.row + len(rows) - 1)

    def arm(self, gap: int, ops: str) -> None:
        """Skip ``gap`` inputs, then run ``ops`` if the next one is zero."""
        self.text("," * gap + _READ)
        room = max(1, len(ops) - 1)
        self.block(
            [
                "#v)-" + " " * (room - 1) + "}",
                " }" + ops + " " * (room + 1 - len(ops)) + "^",
            ]
        )

    def test(self) -> None:
        """At an edge, go round to the next row, or past it on a zero counter."""
        edge = self.width - 4 if self.step == 1 else 3
        self.put(self.row, edge, "#v)v", self.step)

    def render(self) -> str:
        rows: list[dict[int, str]] = [
            {} for _ in range(max(row for row, _ in self.grid) + 1)
        ]
        for (row, col), char in self.grid.items():
            rows[row][col] = char
        return "\n".join(
            "".join(cells.get(col, " ") for col in range(max(cells) + 1))
            for cells in rows
        )


def _pick() -> list[str]:
    """Turn the depth beside the last input's cell into its answer.

    Counting up from each depth, the beam leaves at zero, adding the answer.
    A nonzero cell sends it to the other of two rows, further on.
    """
    rows = {0: dict(enumerate("#v)->")), 1: dict(enumerate(" }>+"))}
    rows[0][6], rows[1][6] = "}", "^"
    col = 7
    for count in range(TOP_LEVEL + 1):
        row = count % 2
        one = "+" * (count % 4 in (2, 3))
        more = "+" * (count > 0)
        if count < TOP_LEVEL:
            text = f"{more}#{'^' if row else 'v'}){one}x"
            turn = col + len(more) + 1
            rows[1 - row][turn] = "}"
        else:
            text = f"{more}{one}x"
            turn = col
        rows[row].update(enumerate(text, col))
        col = turn + 1 + len(one)
    return [
        "".join(cells.get(at, " ") for at in range(max(cells) + 1))
        for cells in rows.values()
    ]


def _change(amount: int) -> str:
    """Deepen a cell by ``amount``, or raise it."""
    return "-" * amount if amount > 0 else "+" * -amount


def _paths(places: list[list[int]]) -> list[list[int]]:
    """Choose each cell's depth in every chunk, then again to even the rows.

    The widest row sets the grid's width, so the second choice prices a move by
    how near that its row already is.
    """
    paths = [levels(place, low=1) for place in places]
    chunks = range(1, len(places[0]))
    used = [sum(abs(path[i] - path[i - 1]) for path in paths) for i in chunks]
    even = []
    for place, path in zip(places, paths, strict=True):
        for i in chunks:
            used[i - 1] -= abs(path[i] - path[i - 1])
        full = max(used) - 4
        weights = [1, *(3 + 3 * max(0, u - full) ** 2 for u in used)]
        even.append(levels(place, weights, low=1))
        for i in chunks:
            used[i - 1] += abs(even[-1][i] - even[-1][i - 1])
    return min(
        paths,
        even,
        key=lambda rows: max(sum(abs(p[i] - p[i - 1]) for p in rows) for i in chunks),
    )


def laserfuck_chunks(truth_table: str, n: int, split: int) -> str:
    """Look the row up, ``split`` of its inputs counting the chunks."""
    kept = essential_inputs(truth_table, n)
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    table = read_at(truth_table, kept, n)
    count, ahead, beside = gaps[:split], gaps[split:-2], gaps[-2:]
    cells, chunks = 1 << len(ahead), 1 << split
    width = 2 * cells
    # A zero input adds to the counters, so chunks run from the last back.
    starts = range(len(table) - width, -1, -width)
    paths = _paths(
        [[_DEPTH[table[at + 2 * cell :][:2]] for at in starts] for cell in range(cells)]
    )
    moves = [
        [_change(path[i] - path[i - 1]) for path in paths] for i in range(1, chunks)
    ]
    pick = _pick()
    beam = _Beam(
        max(
            max(map(len, pick)) + 2,
            # The ring spans cells + 10 columns, clear of the west edge's lane.
            cells + 11,
            cells + 9 + max(len("".join(move)) for move in moves),
        )
    )

    # Cell 0 reads; cell -1 sums all the chunk inputs but the last, and the
    # counters and cells lie past it.
    for rank, gap in enumerate(count[:-1]):
        beam.arm(gap, "<" + "+" * (1 << (split - 2 - rank)) + ">")
    beam.text("<")
    # A ring adds the sum to both counters.
    lap = "-<+" + "<" * (cells + 1) + "+" + ">" * (cells + 2)
    out, back = lap[: cells + 5], lap[cells + 5 :]
    beam.face_right(beam.width - len(out) - 5)
    row, col = beam.row, beam.col
    beam.put(row, col, "}#v)")
    beam.put(row + 1, col + 2, "}" + out + "v")
    beam.put(row + 2, col + 3 + len(out), "{" + back, -1)
    beam.put(row + 2, col, "^")
    beam.col, beam.low = col + 4, row + 2

    beam.text("-<" + "".join("<" + _change(path[0]) for path in paths) + "<<")
    beam.arm(count[-1], ">+<")
    beam.text(">")
    beam.face_right(beam.width - 4)
    beam.test()
    beam.row = beam.low
    for i, move in enumerate(moves, 1):
        beam.row += 1
        if i % 2:
            beam.step = -1
            body = "{-" + "".join(">" + change for change in reversed(move)) + ">"
            beam.put(beam.row, beam.width - 3, body, -1)
        else:
            beam.step = 1
            beam.put(beam.row, 2, "}-" + "".join("<" + change for change in move) + "<")
        if i < chunks - 1:
            beam.test()
    # The last row and both edges' lanes meet on the near counter.
    beam.put(beam.row, 0, "v")
    beam.put(beam.row + 1, beam.width - 1, "{" + ">" * (cells + 1), -1)
    beam.put(beam.row + 1, 0, "v")
    beam.row = beam.low = beam.row + 2
    beam.put(beam.row, 0, "}")
    beam.col, beam.step = 1, 1
    beam.text("-" + "<" * (cells + 1) + "-")

    # Reads walk back over cells they spoil to the one past the pair's.
    for rank, gap in enumerate(ahead):
        beam.arm(gap, ">" * (cells >> rank + 1))
    beam.text("," * beside[0] + _READ)
    if beside[1]:
        beam.text("<" + "," * beside[1] + "-" * (_LASER_BIAS + 2) + ">")
    beam.block(pick)
    return beam.render()
