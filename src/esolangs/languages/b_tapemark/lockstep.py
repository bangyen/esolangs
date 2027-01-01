r"""The lookup whose runs agree under both readings of the post-swap step.

After a swap the readings differ only in which marker steps.  Two moves keep
the runs equal:

* A swap that swaps straight back moves both markers one step under either
  reading.  The program grid's ``00`` heading south (or north) compares the
  pointer's cell with ``0``: a match swaps onto it and the ``%`` beyond, which
  swap back, so a 0 moves the pointer one cell and the beam goes on.  ``%``
  heading east does the same for a ``%`` cell beside a ``%``.
* The one swap that stays, at the end, lands on a detour that only the reading
  standing on the swapped-to cell takes: its ``|`` heading north takes back the
  program grid's step, and a skipped mirror joins the two paths.

So the program grid runs straight through.  A stage reads an input onto the
second grid, and a 0 moves the pointer onto the row or the column where the
stage then writes its pipes; a 1 writes them one off it.  The final swap runs
the second grid's program: its pipes move the program grid's marker east and
south over the table, a cell a row, and ``+!`` prints the one it reaches.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import product
from typing import NamedTuple

from esolangs.generation.projection import WeightedLookup

type _Point = tuple[int, int]

#: The detour after the final swap, around the pointer at (0, 0).  The reading
#: that moved the program grid's marker starts on (0, 0), and its ``|`` heading
#: north takes that step back; the other starts on (0, 1), whose ``*`` skips the
#: mirror that joins it.  Both leave (3, 1) heading east.
_FIXER = {
    (0, 0): "/",
    (-1, 0): "\\",
    (-1, -1): "|",
    (-1, -2): "/",
    (2, -2): "\\",
    (0, 1): "\\",
    (1, 1): "*",
    (2, 1): "\\",
}
#: The pipe after the exit sets the table one column east of the final swap.
_OFFSET = (3, 1)
#: The narrowest fold: two turns and the widest op, ``%*0``.
_NARROWEST = 5


class _Op(NamedTuple):
    """Cells the beam runs in one heading, or in either along a row if None."""

    cells: str
    heading: str | None = None


@dataclass
class _Plan:
    """The program grid's ops, and where the pointer of each run stands.

    ``at`` is the pointer of the run whose inputs so far were 1s, ``split`` the
    other run's offset from it while a stage has them apart.
    """

    ops: list[_Op] = field(default_factory=list)
    at: _Point = (0, 0)
    split: _Point = (0, 0)
    cells: dict[_Point, str] = field(default_factory=dict)

    def go(self, to: _Point) -> None:
        """Move the pointer to ``to``: east or west first, then north or south."""
        dx, dy = to[0] - self.at[0], to[1] - self.at[1]
        self.ops += [_Op("|", "E" if dx > 0 else "W")] * abs(dx)
        self.ops += [_Op("|", "S" if dy > 0 else "N")] * abs(dy)
        self.at = to

    def move(self, dx: int, dy: int) -> None:
        self.go((self.at[0] + dx, self.at[1] + dy))

    def runs(self) -> list[_Point]:
        x, y = self.at
        if self.split == (0, 0):
            return [(x, y)]
        return [(x, y), (x + self.split[0], y + self.split[1])]

    def write(self, char: str) -> None:
        """Write ``char`` at the pointer, which is blank in every run."""
        for point in self.runs():
            if point in self.cells:
                raise AssertionError(f"B-tapemark lockstep writes over {point}")
            self.cells[point] = char
        self.ops.append(_Op("*" + char))

    def read(self) -> None:
        if self.at in self.cells:
            raise AssertionError(f"B-tapemark lockstep reads onto {self.at}")
        self.cells[self.at] = "?"
        self.ops.append(_Op("-"))


class _Layout(NamedTuple):
    """Where each input's slot lies: on row 1 for a column, down ``corner`` else."""

    columns: dict[int, int]
    rows: dict[int, int]
    corner: int
    width: int
    statics: dict[_Point, str]


def _layout(weights: Sequence[int], split: int) -> _Layout:
    """Place the ``split`` light inputs' slots on row 1, the rest down the corner.

    Slots follow the order the inputs are read, so the pointer runs east along
    row 1 and south down the corner.
    """
    used = sorted((w, i) for i, w in enumerate(weights) if w)
    light = {i for _, i in used[:split]}
    # A row stage's pipe moves the marker a row, past every column's.
    width = 1 + sum(w for w, i in used[:split])
    statics = dict(_FIXER)
    statics[_OFFSET] = "|"
    columns: dict[int, int] = {}
    x = _OFFSET[0] + 1
    for i, weight in enumerate(weights):
        if i in light:
            columns[i] = x
            end = x + weight - 1
            # A stage's own cells stand over its slot: the input's %, and the
            # 0 over % that bring the runs together again.
            statics[(x, -1)] = "%"
            statics[(end + 1, -2)] = "0"
            statics[(end + 1, -1)] = "%"
            x = end + 2
    corner = x
    rows: dict[int, int] = {}
    y = 5
    for i, weight in enumerate(weights):
        if weight and i not in light:
            rows[i] = y
            y += weight // width + 4
    if rows:
        statics[(corner, 1)] = "\\"
        statics[(corner, y - 2)] = "+"
        statics[(corner, y - 1)] = "!"
    else:
        statics[(corner, 1)] = "+"
        statics[(corner + 1, 1)] = "!"
    return _Layout(columns, rows, corner, width, statics)


def _row_statics(corner: int, y0: int, length: int) -> dict[_Point, str]:
    """The cells a row stage steps on: three %s by its input, two at its foot."""
    cells = {(corner + dx, y0 - 1): "%" for dx in (-6, -5, -4)}
    cells[(corner - 4, y0 + length - 1)] = "%"
    cells[(corner - 3, y0 + length - 1)] = "%"
    return cells


def _column_stage(plan: _Plan, x0: int, length: int) -> None:
    """Read an input over slot ``x0``; a 0 writes its pipes on row 1, a 1 on row 0."""
    plan.go((x0, -2))
    plan.read()
    plan.ops.append(_Op("00", "S"))
    plan.split = (0, 1)
    plan.move(0, 2)
    for at in range(length):
        if at:
            plan.move(1, 0)
        plan.write("|")
    # The 1's pointer stands on a 0 over the other's %, and steps onto it.
    plan.go((x0 + length, -2))
    plan.ops.append(_Op("00", "S"))
    plan.split = (0, 0)
    plan.at = (x0 + length, -1)


def _row_stage(plan: _Plan, corner: int, y0: int, length: int) -> None:
    """Read an input west of slot ``y0``; a 0 writes its pipes down the corner."""
    for point, char in sorted(
        _row_statics(corner, y0, length).items(), key=lambda pc: pc[0][1]
    ):
        plan.go(point)
        plan.write(char)
    ix = corner - 6
    plan.go((ix, y0 - 2))
    plan.read()
    plan.ops.append(_Op("00", "S"))
    plan.split = (0, 1)
    # The 0's pointer stands on a % beside a %, the 1's on a blank: the 0 steps
    # east, then both do.
    plan.move(1, 0)
    plan.ops.append(_Op("%", "E"))
    plan.split = (1, 1)
    plan.ops.append(_Op("|", "E"))
    plan.at = (plan.at[0] + 1, plan.at[1])
    plan.go((corner - 1, y0 - 1))
    for at in range(length):
        if at:
            plan.move(0, 1)
        plan.write("|")
    # The 1's pointer on a % beside a % steps east; ``*0`` marks the 0's blank,
    # which then steps north onto that %.
    plan.go((corner - 4, y0 + length - 1))
    plan.ops.append(_Op("%*0", "E"))
    plan.cells[(corner - 3, y0 + length)] = "0"
    plan.ops.append(_Op("00", "N"))
    plan.at = (corner - 3, y0 + length - 1)
    plan.split = (0, 0)


def _plan(lookup: WeightedLookup, split: int) -> tuple[list[_Op], dict[_Point, str]]:
    """Return the program grid's ops and its table, from the final swap."""
    weights = lookup.weights
    layout = _layout(weights, split)
    plan = _Plan()
    # The statics by row 1 in one sweep east, down one column and up the next.
    columns = sorted({x for x, y in layout.statics if y <= 1})
    for turn, column in enumerate(columns):
        for row in sorted(
            (y for x, y in layout.statics if x == column and y <= 1),
            reverse=turn % 2 == 1,
        ):
            plan.go((column, row))
            plan.write(layout.statics[(column, row)])
    width = layout.width
    for i, weight in enumerate(weights):
        if i in layout.columns:
            _column_stage(plan, layout.columns[i], weight)
        elif i in layout.rows:
            _row_stage(plan, layout.corner, layout.rows[i], weight // width)
        else:
            # An ignored input is read where nothing else stands.
            plan.go((-3 - i, -6))
            plan.read()
    # The rest, each the nearest to the pointer.
    rest = {point for point in layout.statics if point not in plan.cells}
    while rest:
        point = min(
            rest, key=lambda p: (abs(p[0] - plan.at[0]) + abs(p[1] - plan.at[1]), p)
        )
        rest.remove(point)
        plan.go(point)
        plan.write(layout.statics[point])
    plan.go((0, 0))
    # A 0 writes its stage's pipes: each input vector's cell, its answer there.
    table: dict[_Point, str] = {}
    used = [i for i, weight in enumerate(weights) if weight]
    for bits in product((0, 1), repeat=len(used)):
        dx, dy, index = 1, 0, 0
        for i, bit in zip(used, bits, strict=True):
            index += weights[i] * bit
            if not bit:
                if i in layout.columns:
                    dx += weights[i]
                else:
                    dy += weights[i] // width
        answer = lookup.table[index]
        if table.setdefault((dx, dy), answer) != answer:
            raise AssertionError("B-tapemark lockstep puts two answers in a cell")
    return plan.ops, table


#: Fold depths tried: a tooth's legs are cut to this many cells at most.
_DEPTHS = (2, 3, 4, 6, 8, 12, 16)


def _splits(used: int, width: int | None) -> set[int]:
    """How many inputs take columns: about half, and the most a ``width`` fits."""
    middle = (used + 1) // 2
    splits = {split for split in (middle - 1, middle, middle + 1) if 0 <= split <= used}
    if width is not None:
        # The table is 2**split + 1 columns wide.
        splits.add(max(0, min(used, (max(width, 2) - 1).bit_length() - 1)))
    return splits


def _folds(wide: int, width: int | None) -> set[int]:
    """The fold widths to try, ``wide`` the table's."""
    folds = {5, 8, 12, wide, wide + wide // 2, 2 * wide}
    return folds if width is None else {*folds, width}


def layouts(lookup: WeightedLookup, width: int | None = None) -> list[str]:
    """Return ``lookup``'s layouts, their answers the same under both readings."""
    used = sorted(weight for weight in lookup.weights if weight)
    # Rows need place values; a table indexed by a count of 1s has none.
    binary = used == [1 << k for k in range(len(used))]
    splits = _splits(len(used), width) if binary else {len(used)}
    drawn = []
    for split in sorted(splits):
        ops, table = _plan(lookup, split)
        # _render writes a row from column 0: a cell west of it would misplace.
        assert min(x for x, _ in table) >= 0, "B-tapemark table west of column 0"
        wide = max(x for x, _ in table) + 1
        for fold in sorted({max(fold, _NARROWEST) for fold in _folds(wide, width)}):
            drawn += [_folded(ops, table, fold, depth) for depth in _DEPTHS]
    return drawn


class _Tooth(NamedTuple):
    """A detour off a row: ``first`` heading ``way``, then ``second`` back."""

    way: str
    first: str
    second: str

    @property
    def reach(self) -> int:
        return max(len(self.first), len(self.second)) + 1


@dataclass
class _Row:
    heading: str
    items: list[str | _Tooth] = field(default_factory=list)
    used: int = 0

    def reach(self, way: str) -> int:
        return max(
            (t.reach for t in self.items if isinstance(t, _Tooth) and t.way == way),
            default=0,
        )


def _legs(group: Sequence[_Op], depth: int) -> list[tuple[str, str]]:
    """Split a vertical group into legs of one heading, ``depth`` cells at most.

    A write or a read takes the heading of the move after it, or before it.
    """
    headings = [op.heading for op in group]
    after = None
    for at in range(len(group) - 1, -1, -1):
        after = headings[at] or after
        headings[at] = after
    before = None
    for at, heading in enumerate(headings):
        before = heading or before
        headings[at] = before
    legs: list[tuple[str, str]] = []
    for op, way in zip(group, headings, strict=True):
        assert way is not None
        if legs and legs[-1][0] == way and len(legs[-1][1]) + len(op.cells) <= depth:
            legs[-1] = (way, legs[-1][1] + op.cells)
        else:
            legs.append((way, op.cells))
    return legs


def _teeth(legs: list[tuple[str, str]]) -> list[_Tooth]:
    teeth: list[_Tooth] = []
    at = 0
    while at < len(legs):
        way, first = legs[at]
        second = ""
        if at + 1 < len(legs) and legs[at + 1][0] != way:
            second = legs[at + 1][1]
            at += 1
        teeth.append(_Tooth(way, first, second))
        at += 1
    return teeth


def _rows(ops: Sequence[_Op], width: int, depth: int) -> list[_Row]:
    """Pack ops into rows that turn at both ends, vertical runs into teeth."""
    rows = [_Row("E")]

    def place(cells: int, heading: str | None) -> _Row:
        for _ in range(2):
            row = rows[-1]
            if heading in (None, row.heading) and row.used + cells <= width - 2:
                break
            rows.append(_Row("W" if row.heading == "E" else "E"))
        row = rows[-1]
        row.used += cells
        return row

    at = 0
    while at < len(ops):
        if ops[at].heading in ("E", "W") or (
            ops[at].heading is None and not _vertical_next(ops, at)
        ):
            place(len(ops[at].cells), ops[at].heading).items.append(ops[at].cells)
            at += 1
            continue
        end = at
        while end < len(ops) and ops[end].heading not in ("E", "W"):
            end += 1
        while ops[end - 1].heading is None:
            end -= 1
        for tooth in _teeth(_legs(ops[at:end], depth)):
            place(2, None).items.append(tooth)
        at = end
    return rows


def _vertical_next(ops: Sequence[_Op], at: int) -> bool:
    """Whether the ops from ``at`` reach a vertical move before a horizontal one."""
    for op in ops[at:]:
        if op.heading is not None:
            return op.heading in ("S", "N")
    return False


def _folded(
    ops: Sequence[_Op], table: dict[_Point, str], width: int, depth: int
) -> str:
    """Lay the ops along rows ``width`` wide, teeth ``depth`` deep, the table under."""
    cells, end = _draw(_rows(ops, width, depth), width)
    cells[(0, end)] = "%"
    for (dx, dy), char in table.items():
        cells[(dx, end + dy)] = char
    return _render(cells)


def _draw(rows: list[_Row], width: int) -> tuple[dict[_Point, str], int]:
    """Draw the rows from (0, 0); return the cells and the beam's last row."""
    if rows[-1].heading == "E":
        rows.append(_Row("W"))
    cells: dict[_Point, str] = {}
    y = 0
    cells[(0, y)] = ">"
    for index, row in enumerate(rows):
        east = row.heading == "E"
        side = 1 if east else -1
        x = 1 if east else width - 2
        for item in row.items:
            if isinstance(item, str):
                for char in item:
                    cells[(x, y)] = char
                    x += side
                continue
            sign = 1 if item.way == "S" else -1
            # Into the tooth and out of its tip: E or W to S or N and back.
            into = "\\" if east == (sign > 0) else "/"
            back = "/" if into == "\\" else "\\"
            tip = y + sign * item.reach
            cells[(x, y)] = into
            for step, char in enumerate(item.first, 1):
                cells[(x, y + sign * step)] = char
            cells[(x, tip)] = into
            cells[(x + side, tip)] = back
            for step, char in enumerate(item.second, 1):
                cells[(x + side, tip - sign * step)] = char
            cells[(x + side, y)] = back
            x += 2 * side
        below = row.reach("S")
        if index + 1 < len(rows):
            under = y + below + rows[index + 1].reach("N") + 1
            end = width - 1 if east else 0
            cells[(end, y)] = "\\" if east else "/"
            cells[(end, under)] = "/" if east else "\\"
            y = under
        else:
            cells[(0, y)] = "/"
            y += below + 1
    return cells, y


def _render(cells: dict[_Point, str]) -> str:
    """Each row from its first column to its last drawn cell, blanks as spaces.

    One pass puts each cell into its row's list, grown with spaces as it goes,
    not a lookup a column: every candidate layout is rendered before the least
    ships.
    """
    rows: dict[int, list[str]] = {}
    for (x, y), char in cells.items():
        line = rows.get(y)
        if line is None:
            line = rows[y] = []
        if x >= len(line):
            line.extend(" " * (x + 1 - len(line)))
        line[x] = char
    return "\n".join("".join(rows.get(y, ())) for y in range(min(rows), max(rows) + 1))
