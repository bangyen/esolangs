"""Fill a drawn grid's blanks with instructions that do nothing where they stand.

The page defines five instructions and no blank cell, so a generated grid may
hold none.  A blank is filled by what reaches it: a dataflow over the grid's
states (row, column, heading, and the tape cells within :data:`_REACH` of the
pointer, each 0, 1 or unknown) finds every state the counter can be in at each
cell, from every input.  It starts with the whole tape unknown, as no
cell's starting value is assumed; an input's slot writes either bit, and a
``?`` over an unknown cell goes both ways.  Every state of a real run is
among them.  A blank that every such state meets over a 0 becomes ``?``, one
over a 1 becomes ``1``, and one no state reaches becomes ``?``.  Each fill
leaves every state's successor as it was, so the grid runs exactly as the
blank one did, on every input.

A blank met over a 1 and a 0, or over an unknown cell, has no fill that is
sure to do nothing, and the grid is refused: :func:`fill_blanks` returns None.

The states kept at a cell are bounded by the window, not by the grid, so the
work is linear in the grid's cells.
"""

from esolangs.generation.template import TemplateLayout

#: How many cells either side of the pointer the dataflow remembers.
_REACH = 2
_UNKNOWN = 2
#: Row and column steps, clockwise from right, as the interpreter turns.
_HEADINGS = ((0, 1), (1, 0), (0, -1), (-1, 0))
#: The marker of an input's slot in a template.
_SLOT = "$"


def filled(layout: TemplateLayout) -> TemplateLayout | None:
    """Return ``layout`` with every blank filled, or None where one cannot be."""
    source = fill_blanks(layout.source)
    if source is None:
        return None
    spans = tuple((at, at + 1) for at, char in enumerate(source) if char == _SLOT)
    if len(spans) != len(layout.spans):
        raise AssertionError("a slot was lost in the fill")
    return TemplateLayout(source, spans, layout.setters)


def fill_blanks(source: str) -> str | None:
    """Return ``source`` padded to a rectangle, every blank filled, or None.

    A ``$`` is an input's slot, which writes either bit.
    """
    lines = source.split("\n")
    width = max(map(len, lines))
    rows = [list(line.ljust(width)) for line in lines]
    met = _met(rows, width)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char == " ":
                values = met.get((y, x), 0)
                if values not in _FILLS:
                    return None
                row[x] = _FILLS[values]
    return "\n".join("".join(row) for row in rows)


#: A blank's fill by the values met there: none, only 0s, only 1s.
_FILLS = {0: "?", 0b01: "?", 0b10: "1"}

#: A state: row, column, heading, and the window's cells, the pointer's in the
#: middle.
type _State = tuple[int, int, int, tuple[int, ...]]


def _met(rows: list[list[str]], width: int) -> dict[tuple[int, int], int]:
    """Return, for each blank reached, a mask of the pointer values met there.

    Bit 0 is a 0, bit 1 a 1 and bit 2 an unknown cell.
    """
    height = len(rows)
    middle = _REACH
    unknown = (_UNKNOWN,) * (2 * _REACH + 1)
    start: _State = (0, width - 1, 0, unknown)
    seen = {start}
    todo = [start]
    met: dict[tuple[int, int], int] = {}
    while todo:
        y, x, heading, window = todo.pop()
        char = rows[y][x]
        value = window[middle]
        if char == " ":
            met[y, x] = met.get((y, x), 0) | 1 << value
            nexts = [(heading, window)]
        elif char in "01":
            nexts = [(heading, _set(window, int(char)))]
        elif char == _SLOT:
            nexts = [(heading, _set(window, 0)), (heading, _set(window, 1))]
        elif char == ">":
            nexts = [(heading, (*window[1:], _UNKNOWN))]
        elif char == "<":
            nexts = [(heading, (_UNKNOWN, *window[:-1]))]
        elif value == 1:
            nexts = [((heading + 1) % 4, window)]
        elif value == 0:
            nexts = [(heading, window)]
        else:
            nexts = [(heading, _set(window, 0)), ((heading + 1) % 4, _set(window, 1))]
        for turned, after in nexts:
            dy, dx = _HEADINGS[turned]
            state: _State = ((y + dy) % height, (x + dx) % width, turned, after)
            if state not in seen:
                seen.add(state)
                todo.append(state)
    return met


def _set(window: tuple[int, ...], value: int) -> tuple[int, ...]:
    """Return ``window`` with the pointer's cell ``value``."""
    return (*window[:_REACH], value, *window[_REACH + 1 :])
