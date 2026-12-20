"""Turning rings on two lists that give up their middle item.

``("get", c, j, k)`` takes the item at ``(n - 1) // 2`` off list ``c`` of ``n`` and goes
to ``j`` if it is 1 and ``k`` if it is 0.  ``("put", c, j, bit)`` adds one to the end.

While a program puts one back for each that it gets, what is from the middle on is a
queue, and the rest stays.  All but one cell of the ring of
:mod:`tests.support.turning_ring` is there, three bits to a cell, and that one is in the
state.  The other list has only padding.  To double, it gets more of that, one for each
bit, and then the new ring.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from itertools import product

from tests.support.counter_machine import Machine
from tests.support.turning_ring import BLANK, CELLS, END, MIDDLE, Ring, State

_CODE = dict(zip(CELLS, product((0, 1), repeat=3), strict=False))
_NAMES = {code: cell for cell, code in _CODE.items()}

#: What to do, the state, which list has the ring, and the cell that is held.
type _Place = tuple[str, State, int, str]


def padded(cells: str) -> tuple[list[int], list[int]]:
    """Return the two lists that stand for a ring."""
    queue = [bit for cell in cells for bit in _CODE[cell]]
    return [0] * (len(queue) - 1) + queue, [0] * (len(queue) - 1)


def ring(items: list[int]) -> str:
    """Return the ring that a list holds."""
    queue = items[(len(items) - 1) // 2 :]
    return "".join(
        _NAMES[queue[at], queue[at + 1], queue[at + 2]]
        for at in range(0, len(queue), 3)
    )


#: What is in the list at the start; a blank is in the state.
START = END + MIDDLE


def simulate(
    machine: Machine, lists: tuple[list[int], list[int]], cap: int
) -> int | None:
    """Run on the lists in place, and return the steps."""
    state = 0
    for step in range(cap):
        if state == len(machine):
            return step
        op, which, *to = machine[state]
        items, state = lists[which], to[0]
        if op == "put":
            items.append(to[1])
        elif not items.pop((len(items) - 1) // 2):
            state = to[1]
    return None


class _Writer:
    def __init__(self) -> None:
        self.machine: Machine = []
        self.begins: dict[_Place, int] = {}
        #: Puts that go on to a place, and the places still to write.
        self.waiting: list[tuple[int, _Place]] = []

    def put(self, which: int, bit: int) -> int:
        self.machine.append(("put", which, len(self.machine) + 1, bit))
        return len(self.machine) - 1

    def jump(self, at: int, to: int) -> None:
        op, which, _, bit = self.machine[at]  # type: ignore[misc]
        self.machine[at] = (op, which, to, bit)

    def swap(self, side: int, held: str, cells: Collection[str]) -> Iterator[str]:
        """Read a cell and write another; yield each that may be read.

        What is written after a yield follows the last put.
        """
        machine = self.machine

        def ask(known: tuple[int, ...]) -> Iterator[str]:
            at = len(machine)
            machine.append(("get", side, at, at))
            for bit in (1, 0):
                code = (*known, bit)
                if any(_CODE[cell][: len(code)] == code for cell in cells):
                    go = [*machine[at][2:]]
                    go[1 - bit] = len(machine)
                    machine[at] = ("get", side, go[0], go[1])
                    self.put(side, _CODE[held][len(known)])
                    if len(code) < 3:
                        yield from ask(code)
                    else:
                        yield _NAMES[code[0], code[1], code[2]]

        return ask(())

    def go(self, place: _Place) -> None:
        """Go to a place from the last put."""
        self.waiting.append((len(self.machine) - 1, place))


def lower(ring: Ring) -> Machine:
    """Return the machine, which halts with the ring's ``$`` in the state."""
    w = _Writer()
    rules: dict[State, dict[str, tuple[str, State]]] = {}
    for (state, cell), rule in ring.rules.items():
        rules.setdefault(state, {})[cell] = rule
    todo: list[_Place] = [("run", ring.first, 0, BLANK)]
    while todo:
        place = todo.pop()
        if place in w.begins:
            continue
        kind, state, side, held = place
        w.begins[place] = len(w.machine)
        known = len(w.waiting)
        if kind == "run" and state == ring.halt:
            if held == END:
                del w.begins[place]
                continue
            for cell in w.swap(side, held, CELLS):
                w.go(("run", state, side, cell))
        elif kind == "run":
            for cell in w.swap(side, held, rules[state]):
                written, then = rules[state][cell]
                kind = "fill" if state in ring.doubling else "run"
                w.go((kind, then, side, written))
        else:
            _double(w, place)
        todo += [place for _, place in w.waiting[known:] if not _ends(place, ring)]
    for at, place in w.waiting:
        w.jump(at, w.begins.get(place, len(w.machine)))
    return w.machine


def _ends(place: _Place, ring: Ring) -> bool:
    return place[0] == "run" and place[1] == ring.halt and place[3] == END


def _double(w: _Writer, place: _Place) -> None:
    """Go round twice, each time until the cell that is held at first.

    It was just written, and is the only one of its kind.
    """
    kind, state, side, held = place
    first, _, cell = held.partition(":")
    cell = cell or first
    for seen in w.swap(side, BLANK if kind == "copied" else cell, CELLS):
        if kind == "fill":
            if seen == first:
                w.go(("copy", state, side, first))
                continue
            for _ in range(3):
                w.put(1 - side, 0)
            w.go(("fill", state, side, f"{first}:{seen}"))
        elif seen == first:
            w.go(("run", state, 1 - side, first))
        else:
            for bit in (*_CODE[seen], *_CODE[BLANK]):
                w.put(1 - side, bit)
            w.go(("copied", state, side, first))
