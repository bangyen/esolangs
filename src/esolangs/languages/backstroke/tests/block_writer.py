"""Write a block of Backstroke instructions that walks along a tape.

The tape is to the left of the block, in groups of cells that are blank or ``TRUE``.
One instruction moves the whole block by a group.  Nothing can be made or erased, so a
number is the distance between two ``TRUE``s of one track, and each place in the code
has one way to get there.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

#: It swaps the second and third instruction after it.
TRUE = "[(0) 1 3 2]"
BLANK = "[(0)]"


def printed_cells(dump: str) -> list[str]:
    """The instructions an ``Instructions:`` dump lists, the pointer's mark
    dropped and the nops at the ends trimmed."""
    cells = [f"[{body}]" for body in re.findall(r"\[([^\[\]]*)\]", dump)]
    while cells and cells[-1] == BLANK:
        cells.pop()
    while cells and cells[0] == BLANK:
        cells.pop(0)
    return cells


#: What an instruction puts in each place of the block, by the place it was in.  The
#: group of cells beside the block has negative places.
type Moves = dict[int, int]


def swap(one: int, other: int) -> Moves:
    return {one: other, other: one}


@dataclass
class Jump:
    """An instruction that swaps places with a blank and goes on from there."""

    at: int = 0
    to: int = 0
    #: Whether it was in the next place until a cell brought it here.
    brought: bool = False


@dataclass
class Writer:
    #: How many cells a group has.
    tracks: int
    code: list[Callable[[], Moves] | None] = field(default_factory=list)
    #: Where an instruction runs, if it is brought to another place for that.
    runs: dict[int, int] = field(default_factory=dict)

    @property
    def here(self) -> int:
        return len(self.code)

    def emit(self, moves: Callable[[], Moves] | None = None) -> None:
        self.code.append(moves)

    def step(self, count: int) -> None:
        """Move the block this many groups along the tape, or back if below 0."""

        def out() -> Moves:
            size = len(self.code)
            block = {at - self.tracks: at for at in range(size)}
            return block | {size - k: -k for k in range(1, self.tracks + 1)}

        def back() -> Moves:
            size = len(self.code)
            block = {at + self.tracks: at for at in range(size)}
            return block | {k: size + k for k in range(self.tracks)}

        for _ in range(abs(count)):
            self.emit(out if count > 0 else back)

    def grab(self, track: int) -> None:
        """Swap the cell with the last place but one, which is blank otherwise."""
        self.emit(lambda: swap(track - self.tracks, len(self.code) - 2))

    def choose(self, track: int, places: Callable[[], tuple[int, int]]) -> None:
        """Swap two places if the cell is true: bring all three here and back."""
        here = self.here

        def there() -> Moves:
            one, other = places()
            moves = {
                here + 1: track - self.tracks,
                here + 2: here + 1,
                here + 3: one,
                here + 4: other,
            }
            left = sorted(moves.keys() - set(moves.values()))
            free = sorted(set(moves.values()) - moves.keys())
            return moves | dict(zip(free, left, strict=True))

        self.emit(there)
        self.runs[self.here] = here + 2
        self.emit(lambda: {old: new for new, old in there().items()})

    def jump(self, jump: Jump | None = None) -> Jump:
        jump = jump or Jump()
        jump.at = self.here
        self.emit(lambda: swap(jump.at, jump.to))
        return jump

    def land(self, jump: Jump) -> None:
        """Arrive by one jump, and put it and what it was chosen from back."""
        jump.to = self.here
        self.emit()

        def restore() -> Moves:
            at, to = jump.at, jump.to
            return {at: at + 1, at + 1: to, to: at} if jump.brought else swap(at, to)

        self.emit(restore)

    def branch(self, track: int, blank: Jump | None = None) -> tuple[Jump, Jump]:
        """Jump by the cell; return the jumps on a blank and on a true."""
        here = self.here + 2
        self.choose(track, lambda: (here, here + 1))
        blank = self.jump(blank)
        self.runs[self.here] = here
        true = self.jump()
        true.at, true.brought = here, True
        return blank, true

    def join(self, track: int, blank: Jump, true: Jump) -> None:
        """Arrive by one of two jumps, which the cell tells apart."""
        here = blank.to = true.to = self.here
        self.emit()
        self.choose(track, lambda: (blank.at, true.at))
        self.emit(lambda: swap(here, blank.at))
        self.choose(track, lambda: (blank.at, true.at))

    def seek(self, track: int, step: int) -> None:
        """Go from a true to the next true of the track."""
        again, first = Jump(), self.jump()
        self.join(track, again, first)
        self.step(step)
        _, found = self.branch(track, again)
        self.land(found)

    def add(self, track: int, value: int) -> None:
        self.seek(track, 1)
        self.grab(track)
        self.step(value)
        self.grab(track)
        self.seek(track, -1)


def spell(at: int, moves: Moves) -> str:
    low, high = min(*moves, at), max(*moves, at)
    old = [moves.get(place, place) for place in range(low, high + 1)]
    return (
        "[" + " ".join(f"({k - low})" if k == at else str(k - low) for k in old) + "]"
    )


def spell_block(writer: Writer) -> list[str]:
    """Return the instruction in each place of the block."""
    return [
        spell(writer.runs.get(at, at), moves()) if moves else BLANK
        for at, moves in enumerate(writer.code)
    ]
