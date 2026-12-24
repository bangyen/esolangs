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
"""

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments

#: The first state cell: the 1 of a pass comes to any of the three before it.
_STATES = 4
#: The cells of an input.
_GROUP = 5


def looped(found: Machine, n: int, slot: InputSlot) -> TemplateLayout:
    """Return the program that walks ``found`` over ``n`` inputs, two or more."""
    marks = 2 * len(found.answers)
    # The first marker reads a 0 before any input, so it takes a state from
    # which that leads to the start, or a cell of its own.
    spare = found.start not in found.moves[0]
    first = marks + 2 if spare else 2 * found.moves[0].index(found.start)
    # The items of a state's word; a pass loses four more once there is none.
    word = _rounded(max(marks + 5, first + 7)) - 4
    lost = (word + 4) // _GROUP
    shift = marks + 7
    answers = _STATES + shift
    groups = max(answers + marks + _GROUP, word + 2)

    def state(mark: int, late: int = 0) -> str:
        return ("0" * (2 + mark - late) + "1").ljust(word - late, "0")

    cells = [""] * groups
    for at, moves in enumerate(zip(*found.moves, strict=True)):
        for bit, to in enumerate(moves):
            mark = 2 * at + bit
            cells[_STATES + mark] = state(2 * (to or 0), bit)
            one = to is not None and found.answers[to]
            cells[answers + mark] = "0" * (word - marks + (1 if one else 3) - bit)
    if spare:
        cells[_STATES + first] = state(2 * found.start)
    cells[groups - 3] = "0"
    # Zeros and cells that bring the last 1 where the answer is read.
    slack = 1 + _GROUP * (-(n + 2) % lost)
    size = groups + _GROUP * n + 3 + slack
    begin = ["0"] * (size + 1) + [state(first)]
    begin[groups - 1 : groups + 1] = "11"
    parts: list[str | InputSlot] = [
        "11" + _if_set(begin[: groups + 2]) + "0",
        slot,
        _if_set(begin[groups + 3 :]) + ";",
        "".join(_if_set(cell) + ";" for cell in cells[1:]),
        "10" * (groups - word - 2),
    ]
    for group in range(1, n + 1):
        parts.append("10" * _GROUP + ";")
        if group < n:
            parts += [_if_set("110") + "0", slot]
        else:
            parts.append(_if_set("0" * (4 + shift)))
        parts.append(";;00;00;")
    parts.append(";;;" + "10;" * slack)
    return layout_fragments(tuple(parts))


def _rounded(size: int) -> int:
    return -(-size // _GROUP) * _GROUP


def _if_set(bits: str | list[str]) -> str:
    """Enqueue ``bits`` if the front is a 1."""
    return "".join("0" + bit for bit in "".join(bits))
