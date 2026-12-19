"""Two-counter machines in Backstroke: docs/proofs/turing-completeness.md.

The program is a block of instructions with a tape on its left, whose cells are
blank or ``_TRUE``.  To go along the tape, one instruction moves the whole block.
Nothing can be made or erased, so a number is the distance between two ``_TRUE``s of
one track, and each place in the code has one way to get there.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import pytest

from esolangs.languages.backstroke.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: It swaps the second and third instruction after it.
_TRUE = "[(0) 1 3 2]"
_BLANK = "[(0)]"
#: The tracks: the counters, the history and a number to work with.  Each has a
#: ``_TRUE`` in group 0, at home, and one in group ``1 + value``.
_HISTORY, _SPARE, _TRACKS = 2, 3, 4

#: What an instruction puts in each place of the block, by the place it was in.  The
#: group of cells beside the block has negative places.
type _Moves = dict[int, int]


def _swap(one: int, other: int) -> _Moves:
    return {one: other, other: one}


@dataclass
class _Jump:
    """An instruction that swaps places with a blank and goes on from there."""

    at: int = 0
    to: int = 0
    #: Whether it was in the next place until a cell brought it here.
    brought: bool = False


@dataclass
class _Writer:
    code: list[Callable[[], _Moves] | None] = field(default_factory=list)
    #: Where an instruction runs, if it is brought to another place for that.
    runs: dict[int, int] = field(default_factory=dict)

    @property
    def here(self) -> int:
        return len(self.code)

    def emit(self, moves: Callable[[], _Moves] | None = None) -> None:
        self.code.append(moves)

    def step(self, count: int) -> None:
        """Move the block this many groups along the tape, or back if below 0."""

        def out() -> _Moves:
            size = len(self.code)
            block = {at - _TRACKS: at for at in range(size)}
            return block | {size - k: -k for k in range(1, _TRACKS + 1)}

        def back() -> _Moves:
            size = len(self.code)
            block = {at + _TRACKS: at for at in range(size)}
            return block | {k: size + k for k in range(_TRACKS)}

        for _ in range(abs(count)):
            self.emit(out if count > 0 else back)

    def grab(self, track: int) -> None:
        """Swap the cell with the last place but one, which is blank otherwise."""
        self.emit(lambda: _swap(track - _TRACKS, len(self.code) - 2))

    def choose(self, track: int, places: Callable[[], tuple[int, int]]) -> None:
        """Swap two places if the cell is true: bring all three here and back."""
        here = self.here

        def there() -> _Moves:
            one, other = places()
            moves = {
                here + 1: track - _TRACKS,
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

    def jump(self, jump: _Jump | None = None) -> _Jump:
        jump = jump or _Jump()
        jump.at = self.here
        self.emit(lambda: _swap(jump.at, jump.to))
        return jump

    def land(self, jump: _Jump) -> None:
        """Arrive by one jump, and put it and what it was chosen from back."""
        jump.to = self.here
        self.emit()

        def restore() -> _Moves:
            at, to = jump.at, jump.to
            return {at: at + 1, at + 1: to, to: at} if jump.brought else _swap(at, to)

        self.emit(restore)

    def branch(self, track: int, blank: _Jump | None = None) -> tuple[_Jump, _Jump]:
        """Jump by the cell; return the jumps on a blank and on a true."""
        here = self.here + 2
        self.choose(track, lambda: (here, here + 1))
        blank = self.jump(blank)
        self.runs[self.here] = here
        true = self.jump()
        true.at, true.brought = here, True
        return blank, true

    def join(self, track: int, blank: _Jump, true: _Jump) -> None:
        """Arrive by one of two jumps, which the cell tells apart."""
        here = blank.to = true.to = self.here
        self.emit()
        self.choose(track, lambda: (blank.at, true.at))
        self.emit(lambda: _swap(here, blank.at))
        self.choose(track, lambda: (blank.at, true.at))

    def seek(self, track: int, step: int) -> None:
        """Go from a true to the next true of the track."""
        again, first = _Jump(), self.jump()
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

    def enter(self, edges: list[_Jump]) -> None:
        """Arrive by one of some jumps, and add which one to the history."""
        self.land(edges[-1])
        for edge in reversed(edges[:-1]):
            self.add(_SPARE, 1)
            self.step(1)
            more = self.jump()
            self.land(edge)
            self.step(1)
            self.join(_SPARE, more, self.jump())
            self.step(-1)
        if len(edges) > 1:
            self.push(len(edges))

    def push(self, base: int) -> None:
        """Multiply the history by ``base`` and add the spare number, which is less."""
        below = []
        for _ in range(base - 1):
            self.step(1)
            blank, true = self.branch(_SPARE)
            self.land(true)
            below.append(self.jump())
            self.land(blank)
        self.step(1)
        # The first round comes from here, with a true in one of these groups.
        again, first = _Jump(), self.jump()
        self.join(_SPARE, again, first)
        for jump in reversed(below):
            self.step(-1)
            blank = self.jump()
            self.join(_SPARE, blank, jump)
        blank, true = self.branch(_HISTORY)
        self.land(blank)
        self.step(-1)
        self.add(_HISTORY, -1)
        self.add(_SPARE, base)
        self.step(base)
        self.jump(again)
        self.land(true)
        # Now the history is 0: move the spare number there.
        again, first = _Jump(), self.jump()
        self.join(_HISTORY, again, first)
        blank, true = self.branch(_SPARE)
        self.land(blank)
        self.step(-1)
        self.add(_SPARE, -1)
        self.add(_HISTORY, 1)
        self.step(1)
        self.jump(again)
        self.land(true)
        self.step(-1)


def _spell(at: int, moves: _Moves) -> str:
    low, high = min(*moves, at), max(*moves, at)
    old = [moves.get(place, place) for place in range(low, high + 1)]
    return (
        "[" + " ".join(f"({k - low})" if k == at else str(k - low) for k in old) + "]"
    )


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the tape and the block, after an instruction that goes between them."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    reached, queue = [0], [0]
    while queue:
        state = queue.pop()
        for to in machine[state][2:] if state < halt else ():
            if to not in reached:
                reached.append(to)
                queue.append(to)
    first = _Jump()
    into: dict[int, list[_Jump]] = {state: [] for state in reached}
    into[0].append(first)
    edges = {
        state: [_Jump() for _ in machine[state][2:]]
        for state in reached
        if state != halt
    }
    for state, jumps in edges.items():
        for jump, to in zip(jumps, machine[state][2:], strict=True):
            into[to].append(jump)
    w = _Writer()
    w.emit()
    w.jump(first)
    for state, jumps in edges.items():
        op, arg = machine[state][:2]
        w.enter(into[state])
        if op == "inc":
            w.add(arg, 1)
        else:
            w.step(1)
            blank, true = w.branch(arg)
            w.land(true)
            w.step(-1)
            w.jump(jumps[1])
            w.land(blank)
            w.step(-1)
            w.add(arg, -1)
        w.jump(jumps[0])
    w.emit()
    w.emit()
    # A halted run goes to the last place, and on over the blanks behind it.
    for jump in into.get(halt, []):
        jump.to = w.here - 1
    groups = [{0, 1 + value} for value in (*start, 0, 0)]
    tape = [
        _TRUE if group in groups[track] else _BLANK
        for group in reversed(range(max(start) + 2))
        for track in range(_TRACKS)
    ]
    size = len(tape)
    block = [
        _spell(w.runs.get(at, at), moves()) if moves else _BLANK
        for at, moves in enumerate(w.code)
    ]
    block[0] = ""
    begin = _spell(0, {size: 0} | {k: k + 1 for k in range(size)})
    return " ".join([begin, *tape, *block])


def _run(code: str) -> str:
    """Return the counters, from the distances on the tape that is printed."""
    cells = [f"[{cell}]" for cell in native_runner(run)(code)[1:-2].split("] [")]
    size = next(k for k, cell in enumerate(cells) if cell not in (_TRUE, _BLANK))
    first, second = (
        next(
            group
            for group in range(size)
            if cells[size - _TRACKS * (group + 2) + track] == _TRUE
        )
        for track in (0, 1)
    )
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=6, printing=False)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Backstroke", compile_machine, steps=2_000)
