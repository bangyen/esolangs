"""Walk a state machine: the pointer is the state, and an input moves it.

State ``p`` keeps three cells: ``p + 48`` and ``p + 49`` hold the states that
a 0 and a 1 move to, absolute, and ``p + 50`` the answer's character.  With a
toggled input in cell ``i``, ``Move |*i`` steps the pointer by the input's
character and ``Move |0`` on to the state it then stands on.  One ``Move
||*i`` would do both, but the page does not say that an inner ``|`` adds the
pointer to a relative value.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import pairwise

from esolangs.generation.machine import Machine, machines


def walks(entries: str, n: int, kept: list[int]) -> Iterator[str]:
    """Yield the programs that walk a machine of the inputs ``kept``."""
    for order, found in machines(entries, len(kept)):
        for place in _places(found):
            cells = _cells(found, place)
            start = place[found.start]
            for lines in _bodies(n, [kept[i] for i in order], start):
                yield "\n".join(cells + lines)


def _places(found: Machine) -> list[list[int]]:
    """The states' addresses: the start at 0, or else the likeliest move.

    A cell never set is an absolute 0, so a move to address 0 has no line.
    """
    moves = [to for row in found.moves for to in row]
    states = sorted(range(len(found.answers)), key=lambda s: -moves.count(s))
    places = []
    for order in (states, sorted(states, key=lambda s: s != found.start)):
        place = [0] * len(order)
        for rank, state in enumerate(order):
            place[state] = 3 * rank
        places.append(place)
    return places


def _cells(found: Machine, place: list[int]) -> list[str]:
    lines = []
    for state, answer in enumerate(found.answers):
        for bit, row in enumerate(found.moves):
            to = row[state]
            if to is not None and place[to]:
                lines.append(f"Set {place[state] + 48 + bit} {place[to]}")
        if answer is not None:
            lines.append(f"Set {place[state] + 50} {48 + answer}")
    return lines


def _bodies(n: int, order: list[int], start: int) -> Iterator[list[str]]:
    """Yield the lines that read the inputs, walk ``order`` and print."""
    tail = ["Output 50", "Halt"]
    begin = [f"Move {start}"] * (start > 0)
    if order == sorted(order):
        # Each input is walked as it is read, in the one cell.
        step = ["Input *0", "Toggle *0", "Move |*0", "Move |0"]
        lines = [line for i in range(n) for line in (step if i in order else step[:1])]
        yield [*begin, *_repeated(lines, 4, tail)]
        return
    # Every input is stored, by its number or at a pointer that steps.
    plain = [line for i in range(n) for line in (f"Input {i}", f"Toggle {i}")]
    stepping = ["Input 0", "Toggle 0", "Move 1"] * n
    named = [line for i in order for line in (f"Move |*{i}", "Move |0")] + tail
    # Cell n counts through the inputs in the order they are walked.
    counted = [f"Move ||*{n}", "Move |0"]
    for last, here in pairwise(order):
        counted += [f"Set *{n} {here - last}", f"Move ||*{n}", "Move |0"]
    first = [f"Set {n} {order[0]}"] * (order[0] > 0)
    for setup, walk in (
        ([], named),
        (first, _repeated(counted, 3, tail)),
        (first, _repeated(counted, 6, tail)),
    ):
        yield [*setup, *plain, *begin, *walk]
        yield [*setup, *_repeated(stepping, 3, [f"Move *{start}", *walk])]


def _repeated(lines: list[str], period: int, rest: list[str]) -> list[str]:
    """Return ``lines`` then ``rest``, writing one period and copying it on.

    The copies double what stands, over blank lines, or over ``rest`` once
    it is copied past them.  Unless ``lines`` repeat, they are written out.
    """
    written = [*lines, *rest]
    left = len(lines) - period
    if left <= 0 or lines[period:] != lines[:-period]:
        return written
    options = [written]
    for moved in (False, True):
        sizes = [min(period, left)]
        while (done := sum(sizes)) < left:
            sizes.append(min(done, left - done))
        # The copies stand between the period and the lines they write.
        here, room = period, period + moved + len(sizes)
        code = lines[:period]
        if moved:
            code.append(_copy(here, room + left, room, len(rest)))
        for rank, size in enumerate(sizes):
            source = room if rank else 0
            code.append(_copy(len(code), room + sum(sizes[:rank]), source, size))
        options.append([*code, *([] if moved else [""] * left), *rest])
    return min(options, key=_length)


def _copy(here: int, to: int, source: int, size: int) -> str:
    return f"Copy {to - here} {source - here} {size}"


def _length(lines: Sequence[str]) -> int:
    return sum(map(len, lines)) + len(lines)
