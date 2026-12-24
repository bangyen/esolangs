"""Cyclic tag systems that walk a small state machine.

The place in the cycle of productions is the state.  The queue holds items of
three bits, ``100`` for an input used up, ``010`` and ``001`` for one still to
read, and a state owns ``n + 2`` places of three productions.  The item at its
first place is used up: that appends ``100`` and the zeros that lead from the
end of the pass to the next state's places.  The rest are copied.  The new
``100`` is read last in its pass, so every pass takes as many items and the
first item after the zeros is always the next input.

At the end a ``100`` stands at the first place.  Its zeros lead to empty
productions, where the last ``1`` left meets a ``1`` or, a bit late, nothing.

A 0 appends nothing, so an input is no item yet and three passes make it one
(:func:`_items`).  Those tell only whether an input's item is the one before it
again, so the machine keeps that one too (:func:`_agreeing`).
"""

from collections.abc import Hashable, Sequence

from esolangs.generation.machine import Machine, machine
from esolangs.generation.template import InputSlot


def tag_walk(
    n: int, used: list[int], table: str, slot: InputSlot, limit: int
) -> tuple[list[str], list[str | InputSlot]] | None:
    """Return the productions and queue that walk ``table`` over the inputs ``used``.

    ``table`` has a row for each value of those inputs; the others' bits are
    deleted unread.  None where it needs too many states or at least ``limit``
    characters.
    """
    if (found := machine(table)) is None:
        return None
    found = _agreeing(found)
    items = len(used) + 1
    first, last = _passes(found, items)
    # Every state's places hold a production of three bits for each item.
    if 4 * items * len(first) >= limit:
        return None
    before = _items(used, n)
    rules = min(
        (
            before + _rules(found, order, first, last, items, len(before))
            for order in _orders(found, first)
        ),
        key=lambda rules: sum(map(len, rules)),
    )
    queue: list[str | InputSlot] = ["1"]
    for i in range(n):
        queue += [slot, "1"] if i in used else [slot]
    return rules, [*queue, "1"]


def _items(used: list[int], n: int) -> list[str]:
    """Return the productions that turn the queue into items, a 1 before each input.

    In the first pass a set input appends a zero, so later 1s come one place
    later.  In the second each 1 becomes ``10`` or ``01`` by its place's parity,
    and the last 1 makes up for the lateness, but only behind them.  So the
    third reads them late by the count of set inputs, by parity again: all or
    none come out flipped, and two neighbours agree where the input between
    them is a 1.
    """
    m = len(used)
    rules = ["1"]
    for i in range(n):
        rules += ["0", "1"] if i in used else [""]
    rules.append("0" * m + "1" + "0" * m)
    rules += [("10", "01")[i % 2] for i in range(2 * m + 1)]
    rules += ["0" * (m - late) for late in range(m + 1)]
    rules += [("010", "001")[i % 2] for i in range(3 * m + 2)]
    return rules


def _agreeing(found: Machine) -> Machine:
    """Return the machine over items: a first one, then one like it for each 1.

    A state is one of ``found`` with the last item, and equivalent ones merge.
    """
    size = len(found.answers)
    # State 2s + q is s after the item q; the last one has read no item.
    moves = [
        [
            None if (to := found.moves[item == seen][state]) is None else 2 * to + item
            for state in range(size)
            for seen in (0, 1)
        ]
        + [2 * found.start + item]
        for item in (0, 1)
    ]
    answers = [answer for answer in found.answers for _ in (0, 1)] + [None]
    kinds = _numbered(answers)
    while True:
        finer = _numbered(
            [
                (kind, *(None if to is None else kinds[to] for to in both))
                for kind, *both in zip(kinds, *moves, strict=True)
            ]
        )
        if finer == kinds:
            break
        kinds = finer
    kept = [kinds.index(kind) for kind in range(max(kinds) + 1)]
    zero, one = (
        tuple(None if (to := half[state]) is None else kinds[to] for state in kept)
        for half in moves
    )
    return Machine((zero, one), tuple(answers[state] for state in kept), kinds[-1])


def _numbered[Key: Hashable](keys: Sequence[Key]) -> list[int]:
    """Return each key's number, by first appearance."""
    numbers: dict[Key, int] = {}
    return [numbers.setdefault(key, len(numbers)) for key in keys]


def _passes(found: Machine, items: int) -> tuple[dict[int, int], dict[int, int]]:
    """Return the first and the last pass that starts in each state."""
    now = {found.start}
    first, last = {found.start: 0}, {found.start: 0}
    for done in range(1, items + 1):
        now = {to for s in now for half in found.moves if (to := half[s]) is not None}
        for state in now:
            first.setdefault(state, done)
            last[state] = done
    return first, last


def _orders(found: Machine, first: dict[int, int]) -> list[list[int]]:
    """Return the states by first pass, and in two chains, each by its 0 or 1.

    A move to the next state in order takes no zeros.
    """
    orders = [sorted(first, key=lambda state: (first[state], state))]
    for halves in (found.moves, found.moves[::-1]):
        order = [found.start]
        left = sorted(first)
        left.remove(found.start)
        while left:
            to = next(
                (half[order[-1]] for half in halves if half[order[-1]] in left), None
            )
            order.append(left[0] if to is None else to)
            left.remove(order[-1])
        orders.append(order)
    return orders


def _rules(
    found: Machine,
    order: list[int],
    first: dict[int, int],
    last: dict[int, int],
    items: int,
    start: int,
) -> list[str]:
    """Return the states' productions, the cycle's from ``start`` on."""
    places = 3 * (items + 1)
    at = {state: places * i for i, state in enumerate(order)}
    end = places * len(order)
    cycle = start + end + 3 * items - 2
    rules = [""] * (cycle - start)
    # The last 1 left is read here where the answer is a 1, else a bit later.
    rules[end + 3 * items - 6] = "1"
    for state, place in at.items():
        if last[state] == items:
            late = found.answers[state] == 0
            rules[place] = "0" * ((end + late - place - 3 * items) % cycle)
        if first[state] < items:
            for bit, half in enumerate(found.moves):
                to = half[state]
                assert to is not None
                rules[place + 1 + bit] = "100" + "0" * (
                    (at[to] - place - places) % cycle
                )
            rules[place + 3 * items] = "100"
        # No pass that starts here has an input left further on, ...
        for item in range(1, items - first[state]):
            rules[place + 3 * item + 1 : place + 3 * item + 3] = ["010", "001"]
        # ... nor one used up any nearer.
        for item in range(max(1, items - last[state]), items):
            rules[place + 3 * item] = "100"
    return rules
