"""Two-counter machines on a bit tape, by steps that can all be undone.

A program is made of ``*``, which flips the bit at the head, ``>``, ``<`` and
``(A)``.  On a 0 ``(A)`` does nothing; on a 1 it runs ``A`` once, and then for as
long as the bit at the head is 0.  The tape starts all 0.

The cells form groups of equal size, and each cell of a group belongs to a track.
A counter's track holds a post, a 1 in group 0, and a mark in group ``1 + value``.
Tracks with one cell each, in group 0, hold the state.  What a step forgets is
written on a track for that kind of step, in the group where the clock's mark is.
"""

from __future__ import annotations

from collections.abc import Sequence

from tests.support.counter_machine import Machine

#: The tracks: the counters, the clock, the loop's bit, whether to take 1 off.
_CLOCK, _LOOP, _MORE, _STATES = 2, 3, 4, 7
#: The bits of a stack, up to the group of its mark.
_BITS = 5, 6


def _targets(op: str, to: list[int]) -> list[int]:
    """Return the states that one may go to."""
    return to[:1] if op == "push" else to


class _Writer:
    def __init__(self, size: int) -> None:
        self.size = size
        self.code: list[str] = []
        self.at = 0

    def go(self, track: int, group: int = 0) -> None:
        to = track + group * self.size
        self.code.append((">" if to > self.at else "<") * abs(to - self.at))
        self.at = to

    def flip(self, track: int, group: int = 0) -> None:
        self.go(track, group)
        self.code.append("*")

    def begin(self) -> int:
        """Do what follows, up to ``end``, if the cell is 1; it must stay 1."""
        self.code.append("(")
        return self.at

    def end(self, at: int) -> None:
        self.go(at)
        self.code.append(")")

    def seek(self, *, right: bool) -> None:
        """Move from a 1 to the next 1 of the track."""
        self.code.append(f"({('>' if right else '<') * self.size})")

    def to_mark(self, track: int) -> None:
        """Go from the post to the mark, and call its group 1."""
        self.go(track)
        self.seek(right=True)
        self.at = track + self.size

    def to_post(self, track: int) -> None:
        self.go(track, 1)
        self.seek(right=False)
        self.at = track


def lower(machine: Machine, start: Sequence[int]) -> str:
    """Return the program, which ends at cell 0 with the counters' marks set."""
    halt = len(machine)
    nexts = _STATES + halt + 1
    edges = nexts + halt + 1
    count = sum(len(_targets(op, to)) for op, _, *to in machine)
    past = edges + count
    w = _Writer(past + count)

    def shift(track: int, step: int) -> None:
        w.to_mark(track)
        w.code.append("*")
        w.go(track, 1 + step)
        w.code.append("*")
        w.at = track + w.size
        w.to_post(track)

    for track, value in ((0, start[0]), (1, start[1]), (_CLOCK, 0)):
        w.flip(track)
        w.flip(track, 1 + value)
    w.flip(_STATES)
    w.flip(_LOOP)
    main = w.begin()
    # Only in the first round, with the clock's mark in group 1, is the bit 1.
    w.go(_CLOCK, 1)
    inner = w.begin()
    w.flip(_LOOP)
    w.end(inner)
    edge = edges
    sources: list[tuple[int, int, int]] = []
    for state, (op, arg, *to) in enumerate(machine):
        w.go(_STATES + state)
        active = w.begin()
        if op == "inc":
            shift(arg, 1)
            w.flip(edge)
        elif op == "push":
            shift(arg, 1)
            if to[1]:
                w.to_mark(arg)
                w.flip(_BITS[arg], 1)
                w.to_post(arg)
            w.flip(edge)
        elif op == "pop":
            # The edge tells which bit it was, so the bit can go.
            w.flip(_MORE)
            w.go(arg, 1)
            inner = w.begin()
            w.flip(_MORE)
            w.flip(edge + 2)
            w.end(inner)
            w.go(_MORE)
            inner = w.begin()
            w.flip(edge + 1)
            w.to_mark(arg)
            w.go(_BITS[arg], 1)
            one = w.begin()
            w.to_post(arg)
            w.flip(edge)
            w.flip(edge + 1)
            w.to_mark(arg)
            w.end(one)
            w.to_post(arg)
            w.go(edge)
            one = w.begin()
            w.to_mark(arg)
            w.flip(_BITS[arg], 1)
            w.to_post(arg)
            w.end(one)
            shift(arg, -1)
            w.end(inner)
            for at in (edge, edge + 1):
                w.go(at)
                inner = w.begin()
                w.flip(_MORE)
                w.end(inner)
        else:
            # The counter is 0 iff its mark is in group 1.
            w.flip(_MORE)
            w.go(arg, 1)
            inner = w.begin()
            w.flip(_MORE)
            w.flip(edge + 1)
            w.end(inner)
            w.go(_MORE)
            inner = w.begin()
            shift(arg, -1)
            w.flip(edge)
            w.end(inner)
            w.go(edge)
            inner = w.begin()
            w.flip(_MORE)
            w.end(inner)
        w.end(active)
        targets = _targets(op, to)
        sources += [(edge + nth, state, target) for nth, target in enumerate(targets)]
        edge += len(targets)
    for at, state, target in sources:
        # The edge tells the old state, which goes, and the next.
        w.go(at)
        inner = w.begin()
        w.flip(_STATES + state)
        w.flip(nexts + target)
        w.to_mark(_CLOCK)
        w.flip(at + count, 1)
        w.to_post(_CLOCK)
        w.end(inner)
    for at, _, _ in sources:
        # And the record clears the edge.
        w.to_mark(_CLOCK)
        w.go(at + count, 1)
        inner = w.begin()
        w.to_post(_CLOCK)
        w.flip(at)
        w.to_mark(_CLOCK)
        w.end(inner)
        w.to_post(_CLOCK)
    shift(_CLOCK, 1)
    for state in range(halt + 1):
        for one, other in ((nexts, _STATES), (_STATES, nexts)):
            w.go(one + state)
            inner = w.begin()
            w.flip(other + state)
            w.end(inner)
    w.go(_STATES + halt)
    inner = w.begin()
    w.flip(_LOOP)
    w.end(inner)
    w.end(main)
    w.go(0)
    return "".join(w.code)


def _size(machine: Machine) -> int:
    """Return how many cells a group has."""
    halt = len(machine)
    count = sum(len(_targets(op, to)) for op, _, *to in machine)
    return _STATES + 2 * (halt + 1) + 2 * count


def counters(machine: Machine, ones: set[int]) -> tuple[int, int]:
    """Return the counters, from the cells that hold a 1 at the end."""
    size = _size(machine)
    first, second = (
        max(cell for cell in ones if cell % size == track) // size - 1
        for track in (0, 1)
    )
    return first, second


def stacks(machine: Machine, ones: set[int]) -> tuple[str, str]:
    """Return the two stacks, the top last, from the cells that hold a 1 at the end."""
    size = _size(machine)
    first, second = (
        "".join(
            str(int(_BITS[arg] + size * (nth + 2) in ones)) for nth in range(height)
        )
        for arg, height in enumerate(counters(machine, ones))
    )
    return first, second
