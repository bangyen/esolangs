"""Walk a state machine in the grid: a state is two rows, the tape only the inputs.

A state's upper row runs right: ``>`` to the next mark, and ``?`` turns down on a 1.
Its lower row runs left: ``>`` to the input, and ``?`` turns up on a 1 in the next
state's column; a 0 goes on, is made 1, and turns up in its own next state's.  A 0
is written over the 1 so that the climb, round the grid's top if need be, passes
every other ``?``; at its state it finds ``1`` and ``?``, and turns right.
The mark after the last input is 0, which runs on, round the row, to one of two
lanes, an answer each: a 1 turns down there and the lower row clears it, so the
lane passes every other ``?`` down to row 1, where the answer's complement is
written and the corner entered (:mod:`.corner`).  The upper row clears the input
before it moves to the next mark, and the lower row the mark after it turns, so
the answer's cell is the only 1 left.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.machine import Machine, copied, machine
from esolangs.generation.template import InputSlot, TemplateToken
from esolangs.languages.vertical_bar.corner import CORNER, CORNER_LOW

#: The lanes' columns, for a 0 and for a 1, and the states' first column.
_LANES = (len(CORNER) + 1, len(CORNER) + 3)
_FIRST = _LANES[1] + 1


def grid_walk(
    table: str, used: list[int], n: int, slot: InputSlot
) -> tuple[TemplateToken, ...] | None:
    """Return the walk of ``table`` over the ``used`` inputs, or None."""
    found = machine(table) if used else None
    return None if found is None else _drawn(found, _columns(found), used, n, slot)


def _moves(found: Machine) -> list[tuple[int, int]]:
    """Return each state's next on a 0 and on a 1."""
    return [(zero or 0, one or 0) for zero, one in copied(found)]


def _columns(found: Machine) -> list[int]:
    """Give each state a column, so that a 0's lies left of a 1's and not next to it.

    A state may have two columns; -1 is an empty one.
    """
    columns = list(range(len(found.answers)))
    for zero, one in _moves(found):
        left = columns.index(zero)
        right = len(columns) - 1 - columns[::-1].index(one)
        if zero == one:
            if left == len(columns) - 1:
                columns.append(-1)
        elif right < left:
            columns += [-1] * (left == len(columns) - 1) + [one]
        elif right == left + 1:
            columns.insert(right, -1)
    return columns


def _drawn(
    found: Machine,
    columns: list[int],
    order: Sequence[int],
    n: int,
    slot: InputSlot,
) -> tuple[TemplateToken, ...]:
    wide = len(columns)
    rows = []
    for state, (zero, one) in enumerate(_moves(found)):
        left = columns.index(zero)
        right = len(columns) - 1 - columns[::-1].index(one)
        if zero == one:
            right = wide
        own = [at for at, to in enumerate(columns) if to == state]
        turns = {left} | ({right} if right < wide else set())
        # The 1 that others climb on may stand in the lower row only where the
        # lower row does not turn and has its input's 0 made 1 anyway.
        apart = bool(turns & set(own)) or max(own) > right
        upper = [" "] * wide
        lower = [" "] * wide
        inner = [at for at in own if left < at < right]
        for at in turns:
            lower[at] = "?"
        for at in own if not apart else []:
            lower[at] = "1"
        sets = inner[0] if inner else left + 1
        lower[sets] = "1"
        for at in {*turns, sets}:
            upper[at] = "0"
        for at in own:
            upper[at] = "?"
        # A second column's ? must not turn a climb from the first.
        for at in own[:-1]:
            upper[at + 1] = "0"
        lane = _LANES[bool(found.answers[state])]
        turn = f"{' ' * len(CORNER)}1".ljust(lane) + "?"
        rows.append(turn.ljust(_FIRST) + "".join(upper) + "0>?")
        if apart:
            rows.append(" " * _FIRST + "".join(" 1"[at in own] for at in range(wide)))
        rows.append(f"{' ' * lane}0".ljust(_FIRST) + "".join(lower) + ">0?")
    # Row 1 from the right end, where the start's 1 turns the counter, down the tape:
    # the last mark, 0, then an input and its mark, 1, a time, to the 1 left of the
    # first input, to climb on.  Then the lanes' turns: a 0's is on a 1, the
    # complement, and a 1's clears it; one cell up, the corner.
    entry = _FIRST + columns.index(found.start)
    load = _load(order, n, slot)
    row1: list[TemplateToken] = [*load, "?".rjust(_FIRST + wide - entry)]
    row1.append("?0?>".rjust(entry - _FIRST + 4) + CORNER)
    row1 = [part[::-1] if isinstance(part, str) else part for part in row1[::-1]]
    width = sum(map(len, row1))
    row0 = [" "] * width
    row0[: len(CORNER)] = CORNER_LOW[::-1]
    row0[entry] = "0"
    for at in (*_LANES, width - 1):
        row0[at] = "1"
    return ("".join(row0) + "\n", *row1, "\n" + "\n".join(map(str.rstrip, rows)))


def _load(order: Sequence[int], n: int, slot: InputSlot) -> list[TemplateToken]:
    """Write the marks and inputs, the last slot first, and end on the climb's 1.

    Mark p is cell 2p and its input 2p + 1; an ignored input writes on a cell whose
    mark is still to come.
    """
    cells = {at: 2 * place + 1 for place, at in enumerate(order)}
    out: list[TemplateToken] = []
    at = 2 * len(order)
    marks = {at: "0", **{cell - 1: "1" for cell in cells.values()}}

    def go(to: int) -> None:
        nonlocal at
        while at != to:
            out.append(marks.pop(at, ""))
            step = 1 if to > at else -1
            out.append("<>"[step > 0])
            at += step

    for place in reversed(range(n)):
        if place in cells:
            go(cells[place])
            out.append(slot)
        else:
            go(max((mark for mark in marks if mark <= at), default=-1))
            out.extend([slot, "0"])
    go(max(marks))
    go(-1)
    out.append("1")
    return [part for part in out if part != ""]
