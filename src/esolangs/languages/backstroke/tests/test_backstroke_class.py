"""Two-counter machines in Backstroke: docs/proofs/turing-completeness.md.

The program is a block of instructions with a tape on its left, whose cells are
blank or ``TRUE``.  To go along the tape, one instruction moves the whole block.
Nothing can be made or erased, so a number is the distance between two ``TRUE``s of
one track, and each place in the code has one way to get there.
"""

from __future__ import annotations

import pytest

from esolangs.languages.backstroke.interpreter import run
from esolangs.languages.backstroke.tests.block_writer import (
    BLANK,
    TRUE,
    Jump,
    Writer,
    spell,
    spell_block,
)
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: The tracks: the counters, the history and a number to work with.  Each has a
#: ``TRUE`` in group 0, at home, and one in group ``1 + value``.
_HISTORY, _SPARE, _TRACKS = 2, 3, 4


class _Writer(Writer):
    def enter(self, edges: list[Jump]) -> None:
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
        again, first = Jump(), self.jump()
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
        again, first = Jump(), self.jump()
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
    first = Jump()
    into: dict[int, list[Jump]] = {state: [] for state in reached}
    into[0].append(first)
    edges = {
        state: [Jump() for _ in machine[state][2:]]
        for state in reached
        if state != halt
    }
    for state, jumps in edges.items():
        for jump, to in zip(jumps, machine[state][2:], strict=True):
            into[to].append(jump)
    w = _Writer(_TRACKS)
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
        TRUE if group in groups[track] else BLANK
        for group in reversed(range(max(start) + 2))
        for track in range(_TRACKS)
    ]
    size = len(tape)
    block = spell_block(w)
    block[0] = ""
    begin = spell(0, {size: 0} | {k: k + 1 for k in range(size)})
    return " ".join([begin, *tape, *block])


def _run(code: str) -> str:
    """Return the counters, from the distances on the tape that is printed."""
    cells = [f"[{cell}]" for cell in native_runner(run)(code)[1:-2].split("] [")]
    size = next(k for k, cell in enumerate(cells) if cell not in (TRUE, BLANK))
    first, second = (
        next(
            group
            for group in range(size)
            if cells[size - _TRACKS * (group + 2) + track] == TRUE
        )
        for track in (0, 1)
    )
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=6, printing=False)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Backstroke", compile_machine, steps=2_000)
