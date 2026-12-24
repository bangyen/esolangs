"""im a queue programs that walk a small state machine, a pass for each input.

The program loops, so one copy of the table serves every input.  A pass is a
row of cells, each some enqueues and a ``;``, and an item's place at its start
picks the cell that sees it.  In turn:

- Cell 0 sees a 1 in the first pass alone, whose queue starts empty but for the
  1 every pass enqueues first.  It enqueues what an ordinary pass starts from.
- State cells: one for state ``s`` and input ``b`` at ``2s + b``.  The marker 1
  that stands there enqueues the next marker.
- Answer cells, as many, where only the last shift brings the marker.
- A group of five cells an input.  Its zeros are enqueued before its cells, so
  the marker ``11`` that a group's second cell enqueues again lands a group on
  in the next pass, whatever came before.  Three behind it is the input's bit,
  which adds a zero in the pass after: the state's marker comes one late.

The ``11`` may come one late itself, by the bit before, so it is two wide and
the bit has two cells; a state's word is one short where its bit was a 1, and
takes that back.  The last group enqueues the shift instead.

After that no word makes up for the removals, a multiple of five more than the
zeros.  The 1 of each pass slides back by as many, past cells that do nothing,
to a place the answer moves by two: there it is the last bit, or adds a 0.

Two numbers' bits come in step from two such rows of groups, a half each, both
markers moving on in every pass.  A marker cannot turn back, so each row has
groups that read nothing between those that do, and the rows read in turn.  A
marker of the second row comes up to two late, by the bit before and by the
first row's, so where no bit is read there it is ``111`` and its groups are
wider.  Two groups take eleven cells in either row, laid out so that the places
the last 1 slides over, 6 and 8 past a multiple of eleven, do nothing.
"""

from typing import NamedTuple

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments

#: The first state cell: the 1 of a pass comes to any of the three before it.
_STATES = 4


class _Group(NamedTuple):
    """The cells a row's marker comes to in a pass."""

    #: Where the marker comes if it is not late, and how late it may be.
    at: int
    late: int
    #: Whether an input is read here, and whether the last pass's bit comes.
    reads: bool
    bit: bool


def looped(
    found: Machine, n: int, slot: InputSlot, *, halves: bool = False
) -> TemplateLayout:
    """Return the program that walks ``found`` over ``n`` inputs, two or more.

    With ``halves``, ``n`` is even and the machine reads the inputs' halves in
    step, the first half's input first.
    """
    # The cells the last 1 slides by in a multiple of, and what a marker of
    # each row enqueues.
    unit, items = (11, (4, 6)) if halves else (5, (4,))
    rows = [_groups(row, n) for row in range(2)] if halves else [_plain(n)]
    length, held = (11 * n // 2 if halves else 5 * n), sum(items)
    marks = 2 * len(found.answers)
    # The first marker reads a 0 before any input, so it takes a state from
    # which that leads to the start, or a cell of its own.
    spare = found.start not in found.moves[0]
    first = marks + 2 if spare else 2 * found.moves[0].index(found.start)
    # The items of a state's word; a pass loses the markers' too once there is
    # none.
    lost = -(-(max(marks + 1, first + 3) + held) // unit) * unit
    word = lost - held
    shift = marks + 3 + held
    answers = _STATES + shift
    groups = max(answers + marks + 5, word + 2)

    def state(mark: int, late: int = 0) -> str:
        return ("0" * (2 + mark - late) + "1").ljust(word - late, "0")

    cells = [""] * groups
    for at, moves in enumerate(zip(*found.moves, strict=True)):
        for bit, to in enumerate(moves):
            mark = 2 * at + bit
            cells[_STATES + mark] = state(2 * (to or 0), bit)
            one = to is not None and found.answers[to]
            zeros = word - marks + held - (3 if one else 1) - bit
            cells[answers + mark] = "0" * zeros
    if spare:
        cells[_STATES + first] = state(2 * found.start)
    cells[groups - 3] = "0"
    # Every pass enqueues as much as it removes while the markers last.
    size = groups + length * len(rows) + items[-1] - 1
    # Cells that bring the last 1 where the answer is read.
    slack = (groups - 6 - size) % lost
    size += slack
    begin = ["0"] * (size + 1) + [state(first)]
    for row, line in enumerate(rows):
        mark = groups - 1 + row * length + line[0].at
        begin[mark : mark + 2] = "11"
    # The first input is read three behind its row's marker.
    read = groups + 2 + rows[0][0].at
    parts: list[str | InputSlot] = [
        "11" + _if_set(begin[:read]) + "0",
        slot,
        _if_set(begin[read + 1 :]) + ";",
        "".join(_if_set(cell) + ";" for cell in cells[1:]),
        "10" * (groups - word - 2),
    ]
    tail: list[list[str | InputSlot]] = [[] for _ in range(size - groups - slack)]
    for row, line in enumerate(rows):
        # The zeros that land a marker on its next group; the second row's come
        # after what the first row's marker enqueued.
        come = [0, *(group.at for group in line[1:]), length]
        behind = sum(items[:row])
        for turn, group in enumerate(line):
            start = row * length + group.at
            zeros = come[turn + 1] - come[turn] - (0 if turn else behind)
            tail[start] += ["10" * zeros]
            act = tail[start + group.late]
            if turn == n - 1:
                act += [_if_set("0" * (held + shift))] if group.reads else []
            else:
                after = line[turn + 1]
                marker = "1" * (after.late + 1)
                if group.reads:
                    act += [_if_set(marker.ljust(items[row] - 1, "0")) + "0", slot]
                else:
                    act += [_if_set(marker.ljust(items[row], "0"))]
            if group.bit:
                for late in range(group.late + 1):
                    tail[start + 2 * group.late + 1 + late] += ["00"]
    for cell in tail:
        parts += [*cell, ";"]
    parts.append("10;" * slack)
    return layout_fragments(tuple(part for part in parts if part))


def _plain(n: int) -> list[_Group]:
    """Return the groups of one row that reads an input in every pass."""
    return [_Group(5 * at, 1, reads=True, bit=True) for at in range(n)]


def _groups(row: int, n: int) -> list[_Group]:
    """Return a row's groups where the first row reads in every other pass."""
    starts = ((1, 6), (2, 5))[row]
    return [
        _Group(
            starts[at % 2] + 11 * (at // 2),
            1 if (reads := at % 2 != row) else 1 + row,
            reads=reads,
            bit=not reads,
        )
        for at in range(n)
    ]


def _if_set(bits: str | list[str]) -> str:
    """Enqueue ``bits`` if the front is a 1."""
    return "".join("0" + bit for bit in "".join(bits))
