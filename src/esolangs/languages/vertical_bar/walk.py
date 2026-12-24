"""Walk a state machine in the grid: a state is two rows, the tape only the inputs.

A state's upper row runs right: ``>`` to the next mark, and ``?`` turns down on a 1.
Its lower row runs left: ``>`` to the input, and ``?`` turns up on a 1 in the next
state's column; a 0 goes on, is made 1, and turns up in its own next state's.  A 0
is written over the 1 so that the climb, round the grid's top if need be, passes
every other ``?``; at its state it finds ``1`` and ``?``, and turns right.
The mark after the last input is 0, which runs on to the answer's loop.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.generation.template import InputSlot, TemplateToken


def grid_walks(
    table: str, n: int, slot: InputSlot
) -> Iterator[tuple[TemplateToken, ...]]:
    """Yield walks of ``table``, the inputs taken in each named order."""
    used = essential_inputs(table, n)
    if not used:
        return
    for order in dict.fromkeys(map(tuple, named_orders(used))):
        found = machine(read_at(table, list(order), n))
        if found is None:
            continue
        for form in numberings(found):
            columns = min(
                (_columns(form, way) for way in _ways(len(form.answers))), key=len
            )
            yield _drawn(form, columns, order, n, slot)


def _ways(states: int) -> tuple[Sequence[int], Sequence[int]]:
    return range(states), range(states)[::-1]


def _moves(found: Machine) -> list[tuple[int, int]]:
    """Return each state's next on a 0 and on a 1."""
    pairs = zip(*found.moves, strict=True)
    return [
        (one or 0 if zero is None else zero, zero or 0 if one is None else one)
        for zero, one in pairs
    ]


def _columns(found: Machine, way: Sequence[int]) -> list[int]:
    """Give each state a column, so that a 0's lies left of a 1's and not next to it.

    A state may have two columns; -1 is an empty one.
    """
    columns = list(way)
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
        accepts = found.answers[state]
        rows.append("".join(upper) + ">?" + ("? 1?" if accepts else "1?"))
        if apart:
            rows.append("".join(" 1"[at in own] for at in range(wide)))
        rows.append("".join(lower) + ">?" + ("?  ?" if accepts else " 0"))
    # Two rows load the tape: a mark, then its input's bit.
    cells = {at: 2 * place + 1 for place, at in enumerate(order)}
    end = 2 * len(order)
    entry = columns.index(found.start)
    load: list[TemplateToken] = [" " * entry + "0" + " " * (wide + 3 - entry)]
    at = cells[min(cells)]
    for place in range(n):
        to = next((cells[later] for later in range(place, n) if later in cells), end)
        load += [">" * (to - at) + "<" * (at - to), slot]
        at = to
        if place not in cells:
            load.append("0")
    load.append(">" * (end - at))
    # The marks from the last one's, 0, back to a 1 left of the first's, to climb
    # on.  The rejecting column, wide + 3, stays empty.
    under = " " * entry + "?" + " " * (wide - entry) + "1< " + "1<<" * len(order) + "0"
    width = sum(map(len, load))
    # The start, top right, must do nothing.
    load.append(" " * (len(under) - 1 - width) + "1? ")
    under = under.ljust(width + 1) + "?"
    lines = [under, *rows]
    return (*load, "\n", "\n".join(line.rstrip() for line in lines))
