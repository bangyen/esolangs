"""brainfuck's scanned table: words of rows a cell, counted down to the row.

The rows are parsed into words: ``0`` is a zero cell, and ``1^j 0 s`` (j ones,
a zero, then the bit s) a cell of ``+j`` if s is 1, ``-j`` if it is 0, so a
cell carries its rows in about ``|v|`` characters plus a ``>``.  A word cut by
the table's end is padded with zeros, rows never asked for.

The inputs are read into a row index R, two bytes from n = 9 (``hi`` the first
n - 8 inputs, ``lo`` the last eight), by
:func:`~esolangs.languages.brainfuck.ping_pong.loop_chain`.  The cells are then
scanned right to left: each counts down one row at a time (its ones, then the
zero, then for a nonzero cell its sign row), and R comes down a row with it;
the row where R passes zero moves its bit to the answer cell A and stops the
scan.  The work cells move one cell left with each table cell read, so a row
takes O(T) passes each carrying the index.  Both index bytes stay at most 255
(the index holds at most sixteen inputs, its own limit), so a cell costs at most
about 2 * 255 steps of moves and counts plus a fixed part: a row takes a
bounded number of commands a cell, linear in T (1,007 * T measured at n = 16).
"""

from collections.abc import Callable
from functools import cache

from esolangs.generation.tape_walk import cancelled
from esolangs.languages.brainfuck.ping_pong import loop_chain
from esolangs.languages.brainfuck.wrap import print_bit, units

#: The work cells, right of the cell X being read (at 0).
_ROLES = ("lo", "hi", "Y", "C", "A", "B", "Bs", "G", "P", "t")
#: Cells that may stand as Y's zero-test cells: zero whenever its test runs.
_SPARE = ("G", "Bs", "t", "B")
#: Every zero test's flag and spare cell lie to its right.
_SIDE = 1
#: The longest run of ones a cell may count, so its value fits a byte.
_RUN = 100
#: Inputs the row index holds: its two bytes, ``hi`` and ``lo``, each at most
#: 255 (eight inputs a byte).  More would wrap ``hi`` and pick the wrong row.
_INDEXED = 16


type Moves = dict[tuple[str, str], int]


class _Asm:
    """Code over named cells, tracking the head, and counting its moves if asked."""

    def __init__(
        self, layout: dict[str, int], at: int, moves: Moves | None = None
    ) -> None:
        self.cells, self.at, self.code, self.moves = layout, at, [""], moves
        self.names = {at: name for name, at in layout.items()}

    def go(self, cell: str | int) -> None:
        to = self.cells[cell] if isinstance(cell, str) else cell
        if self.moves is not None:
            ends = sorted(
                self.names[_SPREAD * round(at / _SPREAD)] for at in (self.at, to)
            )
            if ends[0] != ends[1]:
                key = (ends[0], ends[1])
                self.moves[key] = self.moves.get(key, 0) + 1
        self.code.append(">" * (to - self.at) + "<" * (self.at - to))
        self.at = to

    def put(self, cell: str, text: str) -> None:
        self.go(cell)
        self.code.append(text)

    def inc(self, cell: str, count: int = 1) -> None:
        self.put(cell, units(count))

    def loop(self, cell: str, body: Callable[[], object]) -> None:
        self.put(cell, "[")
        body()
        self.put(cell, "]")

    def move(self, source: str, *targets: str | int) -> None:
        """Add ``source`` to each target, clearing it."""

        def body() -> None:
            self.inc(source, -1)
            for target in targets:
                self.go(target)
                self.code.append("+")

        self.loop(source, body)

    def if_zero(self, cell: str, body: Callable[[], object], side: int) -> None:
        """Run ``body`` if ``cell`` is 0; the next two cells ``side`` are zero."""
        right, left = (">", "<") if side > 0 else ("<", ">")
        at = self.cells[cell]
        self.go(at + side)
        self.code.append("+" + left + "[" + right + "-]" + right + "[" + left)
        self.at = at
        body()
        self.go(at)
        self.code.append(right + "-" + right + "]" + left + left)
        self.at = at


#: Cells this far apart name every move the decoder makes by its two cells.
_SPREAD = 40


@cache
def layout() -> dict[str, int]:
    """Place the work cells by a rule, with no search.

    The decoder's moves between cells are counted once on a spread layout, and
    the cells are placed by the exact minimum linear arrangement of that count
    (:func:`_arranged`): lo and hi each with their two zero-test cells free on
    their right, Y with two of :data:`_SPARE` (or free cells) there.  Of those
    21 candidates the shortest decoder at n = 12 is kept, ties to the cheaper
    arrangement, then the earlier candidate.
    """
    moves: Moves = {}
    spread = {role: _SPREAD * (k + 1) for k, role in enumerate(_ROLES)}
    _decoder(12, spread, moves)
    blocks: list[tuple[str | None, ...]] = [("lo", None, None), ("hi", None, None)]
    blocks += [("C",), ("A",), ("P",)]
    options = []
    choices: list[str | None] = [*_SPARE, None]
    for first in choices:
        for second in choices:
            if first is not None and first == second:
                continue
            rest = [(role,) for role in _SPARE if role not in (first, second)]
            cost, order = _arranged((*blocks, *rest, ("Y", first, second)), moves)
            cells: dict[str, int] = {}
            at = 1
            for unit in order:
                cells |= {role: at + k for k, role in enumerate(unit) if role}
                at += len(unit)
            options.append((len(decoder_at(12, cells)), cost, cells))
    return min(options, key=lambda option: option[:2])[2]


def _arranged(
    units: tuple[tuple[str | None, ...], ...], moves: Moves
) -> tuple[int, tuple[tuple[str | None, ...], ...]]:
    """The cheapest left-to-right order of ``units`` after X, by moves crossed.

    Dynamic programming over the sets of units placed: each boundary between two
    cells costs every move from a cell left of it to one right of it.
    """
    every = {"X"} | {role for unit in units for role in unit if role}

    @cache
    def cut(left: frozenset[str]) -> int:
        """The moves crossing a boundary with ``left`` on its left."""
        return sum(
            moves.get((min(a, b), max(a, b)), 0) for a in left for b in every - left
        )

    @cache
    def best(mask: int) -> tuple[int, tuple[tuple[str | None, ...], ...]]:
        if not mask:
            return 0, ()
        found = None
        for i, unit in enumerate(units):
            if not mask >> i & 1:
                continue
            cost, order = best(mask & ~(1 << i))
            placed = {"X"} | {r for u in order for r in u if r}
            for k in range(len(unit)):
                cost += cut(frozenset(placed | {r for r in unit[:k] if r}))
            if found is None or cost < found[0]:
                found = (cost, (*order, unit))
        assert found is not None
        return found

    return best((1 << len(units)) - 1)


def decoder(n: int) -> str:
    """Code after the table, the head one right of its first cell X."""
    return decoder_at(n, layout())


def decoder_at(n: int, cells: dict[str, int]) -> str:
    """:func:`decoder` on the given layout."""
    return _decoder(n, cells, None)


def _decoder(n: int, cells: dict[str, int], moves: Moves | None) -> str:
    two = n > 8
    asm = _Asm({**cells, "X": 0}, 1, moves)
    order = ["hi", "lo"] if two else ["lo"]
    for cell in order:
        asm.go(cell)
        asm.code.append(loop_chain(n - 8 if cell == "hi" else min(n, 8)))
    asm.inc("C")

    def found() -> None:
        asm.move("B", "A")
        asm.inc("C", -1)

    def emit() -> None:
        """Count R down a row; where it passes 0 the row's bit B is the answer."""

        def low_zero() -> None:
            if two:
                asm.if_zero("hi", found, _SIDE)
                asm.inc("hi", -1)
            else:
                found()

        asm.if_zero("lo", low_zero, _SIDE)
        asm.put("B", "[-]")
        asm.inc("lo", -1)

    def counted_out() -> None:
        asm.put("X", "[-]")
        asm.inc("P")

    def one_row() -> None:
        asm.inc("B")
        emit()
        asm.inc("X", -1)
        asm.inc("Y")
        asm.if_zero("Y", counted_out, _SIDE)

    def sign_row() -> None:
        asm.inc("G", -1)
        emit()
        asm.move("Bs", "B")

    def positive() -> None:
        asm.put("Y", "[-]")
        asm.inc("Bs")
        asm.inc("G")

    def body() -> None:
        asm.move("X", "Y", "t")
        asm.move("t", "X")
        asm.loop("X", one_row)
        asm.loop("Y", positive)
        asm.move("P", "G")
        asm.inc("G")
        asm.loop("G", sign_row)
        live = ("lo", "hi", "C", "A") if two else ("lo", "C", "A")
        for cell in sorted(live, key=asm.cells.__getitem__):
            asm.move(cell, asm.cells[cell] - 1)
        asm.at += 1  # the frame moved one left
        asm.go("C")

    asm.loop("C", body)
    asm.go("A")
    asm.code.append(print_bit())
    return cancelled("".join(asm.code))


def scan(table: str, n: int) -> str | None:
    """Write the table as words and the decoder.

    None if a run is too long, or past :data:`_INDEXED` inputs, where the row
    no longer fits the index's two bytes.
    """
    if n > _INDEXED:
        return None
    cells, at = [], 0

    def bit(row: int) -> str:
        return table[row] if row < len(table) else "0"

    while at < len(table):
        if table[at] == "0":
            cells.append(0)
            at += 1
            continue
        ones = 0
        while at + ones < len(table) and table[at + ones] == "1":
            ones += 1
        if ones > _RUN:
            return None
        cells.append(ones if bit(at + ones + 1) == "1" else -ones)
        at += ones + 2
    return ">".join(units(value) for value in reversed(cells)) + ">" + decoder(n)
