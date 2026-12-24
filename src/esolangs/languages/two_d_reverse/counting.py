r"""2D-Reverse programs that answer by a sum of their inputs at signed weights.

Every row starts in column 0 and runs east.  Its padding wraps the pointer
onto its own ``\``, south into column 0 of the next row, so no row is
indented.  A ring is two such rows, drawn here for the payload ``22``::

    xC    \
    \22+C+x

Entered from the north with memory 1's cell at (0, c), it runs its payload
heading west c times and leaves east past the lower ``x``: the cell's
horizontal value counts the laps, so ``x`` tells the way in from the lap.
``2`` as the payload makes a count a move of memory pointer 2, and
``s++s`` adds twice the count to memory 2's cell.

The program writes the answers by sum into memory 2, sums the inputs in
units of their weights (:func:`_folds`), steps pointer 2 west by the sum and
swaps the answer in.
"""

from collections.abc import Iterable, Iterator, Sequence
from itertools import pairwise
from typing import NamedTuple

from esolangs.generation.projection import SplitLookup

#: Partial folds kept an input; 120 gave the same sizes on six families to n=12.
_KEPT = 30
#: The largest offset carried past what the negative inputs need.
_SPARE = 8
#: Columns of a table row.  Each ring crosses the padded width, so a table on
#: one row would cost a row's length a ring.
_WIDTH = 256
#: Where in the row a ``+`` still adds to memory 1's or memory 2's sum.
_MARKS = str.maketrans("ab", "ba")


class _Sum(NamedTuple):
    """A memory cell holding ``sign`` times a count of ``unit``.

    ``?`` adds 1 to the cell, so it counts an input of the weight's own sign.
    A negative input's count is short by one, a ``+`` at sign 1 makes that
    up, and ``spare`` is the pluses less the negative inputs.  ``seen``: the
    row has a mark where the sign was 1.
    """

    unit: int
    sign: int
    spare: int
    seen: bool


#: The sums on memory 1's and memory 2's cells, and the (unit, spare) of
#: those left behind on memory 1's earlier cells at sign 1.
type _State = tuple[_Sum | None, _Sum | None, tuple[tuple[int, int], ...]]


class _Fold(NamedTuple):
    """Rows done, the row being written, pointer 1's column and the left cells'."""

    rows: tuple[str, ...]
    row: str
    column: int
    left: tuple[int, ...]
    size: int

    def write(self, text: str, columns: int = 0) -> "_Fold":
        """The fold with ``text`` on its row, moving pointer 1 east."""
        length = len(text) - text.count("a")
        return self._replace(
            row=self.row + text, column=self.column + columns, size=self.size + length
        )

    def mark(self) -> "_Fold":
        """The fold whose later pluses for memory 1's sum go here."""
        return self._replace(row=self.row.replace("a", "") + "a")

    def turn(self, payload: str) -> "_Fold":
        """The fold past a ring for memory 1's cell, at (-c, 0)."""
        top, bottom = _ring(payload)
        size = self.size + len(top) + len(bottom) + 3
        return self._replace(
            rows=(*self.rows, _plain(self.row) + "C", top), row=bottom, size=size
        )


def _plain(row: str) -> str:
    return row.replace("a", "").replace("b", "")


def _ring(payload: str) -> tuple[str, str]:
    bottom = f"\\{payload}+C+x"
    return "xC".ljust(len(bottom) - 1) + "\\", bottom


def _moves(
    state: _State, fold: _Fold, units: list[int]
) -> Iterator[tuple[_State, _Fold]]:
    """What can be done between two inputs."""
    here, there, left = state
    if here is None and there is None:
        return
    # Trade the two memories' cells.
    yield (
        (there, here, left),
        fold.write("s")._replace(row=fold.row.translate(_MARKS) + "s"),
    )
    if here is None:
        return
    unit, sign, spare, seen = here
    flipped = fold.write("CC")
    if sign > 0:
        if there is None and spare >= 0:
            parked = fold._replace(row=_plain(fold.row), left=(*fold.left, fold.column))
            yield (None, None, (*left, (unit, spare))), parked.write("1", 1)
    else:
        flipped = flipped.mark()
    yield (_Sum(unit, -sign, spare, seen=True), there, left), flipped
    if seen and spare < 1:
        paid = fold._replace(row=fold.row.replace("a", "+a"), size=fold.size + 1)
        yield (_Sum(unit, sign, spare + 1, seen=True), there, left), paid
    if sign > 0 or spare < 0:
        return
    # A ring counts this sum again in a smaller unit on memory 2's cell.
    for smaller in units:
        ratio = unit // smaller
        if unit % smaller or ratio == 1:
            continue
        total = spare * ratio
        if there is not None:
            if there.unit != smaller or there.sign > 0 or there.spare < 0:
                continue
            total += there.spare
        if total <= _SPARE:
            onto = _Sum(smaller, -1, total, seen=False)
            ring = fold.turn("s" + "+" * ratio + "s")
            yield (onto, None, left), ring.write("1s", 1)


def _add(state: _State, fold: _Fold, weight: int) -> Iterator[tuple[_State, _Fold]]:
    """Embed the next input, of weight 0 where it is ignored."""
    here, there, left = state
    if not weight:
        # On a cell of its own: pointer 1 steps past it, the sum in memory 2.
        if there is not None:
            return
        if here is None:
            yield state, fold.write("?1", 1)
        elif fold.row.endswith("?1s"):  # on the last ignored input's cell
            yield state, fold._replace(row=fold.row[:-2] + "?1s", size=fold.size + 1)
        elif fold.row.endswith("1s"):  # a ring left the sum in memory 2
            row = fold.row[:-1] + "?1s"
            yield (
                state,
                _Fold(fold.rows, row, fold.column + 1, fold.left, fold.size + 2),
            )
        else:
            yield state, fold.write("s1?1s", 2)
        return
    unit, sign = abs(weight), 1 if weight > 0 else -1
    if here is None:
        if sign > 0:
            yield (_Sum(unit, 1, 0, seen=True), there, left), fold.mark().write("?")
        else:
            yield (_Sum(unit, -1, -1, seen=False), there, left), fold.write("?")
            flipped = fold.mark().write("CC?")
            yield (_Sum(unit, -1, -1, seen=True), there, left), flipped
    elif (here.unit, here.sign) == (unit, sign):
        counted = here._replace(spare=here.spare - (sign < 0))
        yield (counted, there, left), fold.write("?")


def _owed(state: _State) -> int:
    """About what the sums of a partial fold still cost: a ring each, and offsets."""
    here, there, left = state
    cost = sum(24 + (2 + spare) * unit for unit, spare in left)
    for held in filter(None, (here, there)):
        cost += 24 + 2 * held.unit
        cost += held.spare * held.unit if held.spare > 0 else -3 * held.spare
    return cost


def _folds(
    weights: Sequence[int], bit: tuple[int, int] | None = None
) -> dict[_State, _Fold]:
    """The shortest fold of the inputs to each state, over the states kept.

    ``bit`` is the weight of one already on a cell and the columns to it, west.
    """
    units = sorted({1, *map(abs, weights)} - {0})
    first = next(i for i, weight in enumerate(weights) if weight)
    left = ((bit[0], 0),) if bit else ()
    start = _Fold((), "", 0, (-bit[1],) if bit else (), 0)
    if first:  # ignored inputs share a cell
        start = start.write("?" * first + "1", 1)
    folds: dict[_State, _Fold] = {(None, None, left): start}

    def settle() -> None:
        waiting = list(folds)
        while waiting:
            state = waiting.pop()
            for moved, fold in _moves(state, folds[state], units):
                if moved not in folds or fold.size < folds[moved].size:
                    folds[moved] = fold
                    waiting.append(moved)

    for weight in weights[first:]:
        settle()
        added: dict[_State, _Fold] = {}
        for state, fold in folds.items():
            for after, longer in _add(state, fold, weight):
                if after not in added or longer.size < added[after].size:
                    added[after] = longer
        kept = sorted(added, key=lambda state: added[state].size + _owed(state))
        folds = {state: added[state] for state in kept[:_KEPT]}
    settle()
    return folds


def _step(left: tuple[tuple[int, int], ...], here: _Sum, fold: _Fold) -> list[str]:
    """The rows stepping pointer 2 west by every sum, the last one's first."""
    units = [unit for unit, _ in left]
    fold = fold.turn("2" * here.unit)
    rows, row = list(fold.rows), fold.row
    columns = [*fold.left, fold.column]
    for unit, (cell, now) in zip(
        reversed(units), reversed(list(pairwise(columns))), strict=True
    ):
        # A row west takes pointer 1 back to the cell, whose sign is 1.
        back = "C" + "1" * (now - cell)
        width = max(len(row), len(back) + 1)
        rows += [row.ljust(width) + "\\", "/" + back.ljust(width - 1) + "/"]
        top, row = _ring("2" * unit)
        rows.append(top)
    return [*rows, row]


def _tables(answers: str, lead: str = "$") -> Iterator[tuple[str, list[str], str, str]]:
    """What is stored, finished rows and an open one writing it, and its repair.

    The answers by sum go west from where pointer 2 ends.  The complement may
    be stored.  Ones at the high end alone may be written by a ring, as -1.
    """
    complement = answers.translate(str.maketrans("01", "10"))
    for stored, repair in ((answers, ""), (complement, "CC+")):
        cells = ("+s" if answer == "1" else "" for answer in reversed(stored))
        yield stored, [], lead + "2".join(cells), repair
        low = stored.find("1")
        if low > 0 and "0" not in stored[low:]:
            top, bottom = _ring("s+s")
            count = _wrapped(lead + "+" * (len(stored) - low) + "CCC")
            # Each pass over the top row steps pointer 2 on, the last to a 0.
            done = [*count, top.replace(" ", "2", 1)]
            row = bottom[1:] + "1" + "2" * (low - 1)
            yield stored, done, row, "+" if repair else "CC"


def _wrapped(row: str) -> list[str]:
    """An eastward row as rows of at most :data:`_WIDTH` columns."""
    step = _WIDTH - 1
    return ["\\" + row[at : at + step] for at in range(0, len(row), step)]


class _Program(NamedTuple):
    """Rows leaving an answer on memory 1's cell, and the columns to a fresh one."""

    rows: list[str]
    past: int
    size: int


def _shortest(
    weights: Sequence[int],
    answers: str,
    limit: int,
    room: int,
    bit: tuple[int, int] | None = None,
) -> _Program | None:
    """The shortest rows for ``answers`` by sum, the least first, or None.

    None from ``limit`` characters, or where the rows times their width pass
    ``room``.  ``bit`` is the weight of an answer already there and the
    columns to it, west; else the program starts here.
    """
    best: _Program | None = None
    size = limit
    lead = "" if bit else "$"
    tables = _tables(answers, lead)
    if min(sum(map(len, [*done, row])) for _, done, row, _ in tables) >= size:
        return None
    for (here, there, left), fold in _folds(weights, bit).items():
        if here is None or there is not None or here.sign > 0 or here.spare < 0:
            continue
        spare = here.spare * here.unit + sum(unit * more for unit, more in left)
        body = _step(left, here, fold)
        swaps = any("s" in row for row in body)
        for stored, done, row, repair in _tables("0" * spare + answers, lead):
            # Pointer 2 waits on sum 0's cell, which a swap needs empty.
            if swaps and stored[0] == "1":
                continue
            rows = [*done, *_wrapped(row + body[0]), *body[1:]]
            rows[-1] += f"s{repair}"
            length = sum(map(len, rows)) + len(rows)
            if len(rows) * max(map(len, rows)) <= room and length < size:
                past = fold.column - (fold.left or (fold.column,))[0] + 1
                best, size = _Program(rows, past, length), length
    return best


def _room(inputs: int) -> int:
    """Rows times width: it bounds the steps outside the rings, O(table)."""
    return (4 << inputs) + 4096


def summed_rows(weights: list[int], answers: str, limit: int) -> list[str] | None:
    """The shortest program for ``answers`` by sum, the least first, or None.

    None from ``limit`` characters.  Its rows times their width bound the
    steps outside the rings, and the sums the rings' laps; None unless that
    product is linear in the table.
    """
    found = _shortest(weights, answers, limit - 1, _room(len(weights)))
    return found and [*found.rows[:-1], found.rows[-1] + "@"]


def split_rows(splits: Sequence[SplitLookup], limit: int) -> list[str] | None:
    """Programs by sum under ``limit``, each one's answer in the next one's sum.

    Each leaves pointer 2 on some cell of its table.  A ``2`` alone on a row
    steps it south, so the next table goes west from there, on a row of memory
    2 nothing has touched.
    """
    weights, table = splits[0].first
    room = _room(len(weights))
    lead = max(i for i, weight in enumerate(weights) if weight) + 1
    turn = str.maketrans("01", "10")

    def least(options: Iterable[_Program | None]) -> _Program | None:
        return min(filter(None, options), key=lambda one: one.size, default=None)

    # The programs for a table's answer and for its complement.
    found = [
        least(
            _shortest([w * way for w in weights[:lead]], bits[::way], limit, room)
            for way in (1, -1)
        )
        for bits in (table, table.translate(turn))
    ]
    for split in splits:
        weights, table = split.second
        last = split is splits[-1]
        start, lead = lead, max((i + 1 for i, w in enumerate(weights) if w), default=0)
        own = weights[start:] if last else weights[start:lead]
        found = [
            least(
                _joined(
                    found[split.state * sign < 0],
                    [weight * sign for weight in own],
                    bits[::sign],
                    abs(split.state),
                    limit,
                    room,
                )
                for sign in (1, -1)
            )
            for bits in ((table,) if last else (table, table.translate(turn)))
        ]
    whole = found[0]
    if whole is None or whole.size >= limit:
        return None
    rows = [*whole.rows[:-1], whole.rows[-1] + "@"]
    return rows if len(rows) * max(map(len, rows)) <= room else None


def _joined(
    before: _Program | None,
    weights: Sequence[int],
    answers: str,
    state: int,
    limit: int,
    room: int,
) -> _Program | None:
    """``before``, then the rows for ``answers`` with its answer weighing ``state``."""
    if before is None:
        return None
    bit = state, before.past
    after = _shortest(weights, answers, limit - before.size, room, bit)
    if after is None:
        return None
    rows = [*before.rows, "2", *after.rows]
    rows[len(before.rows) - 1] += "1" * before.past
    return _Program(rows, after.past, sum(map(len, rows)) + len(rows))
