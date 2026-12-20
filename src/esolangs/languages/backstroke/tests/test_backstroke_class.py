"""Two-counter machines in Backstroke: docs/proofs/turing-completeness.md.

The program is a block of instructions with a tape on its left, whose cells are
blank or ``TRUE``.  To go along the tape, one instruction moves the whole block.
Nothing can be made or erased, so a number is the distance between two ``TRUE``s of
one track, and each place in the code has one way to get there.
"""

from __future__ import annotations

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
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


def _lay(w: Writer, values: tuple[int, ...]) -> str:
    """Return the program: an instruction that goes to the block, the tape and it."""
    tape = [
        TRUE if group in (0, 1 + value) else BLANK
        for group in reversed(range(max(values) + 2))
        for value in values
    ]
    size = len(tape)
    block = spell_block(w)
    block[0] = ""
    begin = spell(0, {size: 0} | {k: k + 1 for k in range(size)})
    return " ".join([begin, *tape, *block])


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program."""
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
    return _lay(w, (*start, 0, 0))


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


@pytest.mark.parametrize("size", range(1, 6))
def test_bits_need_no_history(size: int) -> None:
    """Count up until all bits are 0 again: docs/proofs/efficiency.md.

    The ways into ``down[i]``, from a bit that is now 1 and from the next one's, are
    told apart by the bit.
    """
    w = Writer(size)
    w.emit()
    w.step(1)
    stop, carry = ([Jump() for _ in range(size)] for _ in range(2))
    down = [Jump() for _ in range(size + 1)]
    w.jump(down[size])
    for bit in reversed(range(size)):
        w.join(bit, stop[bit], down[bit + 1])
        w.jump(down[bit])
    for bit in range(size):
        w.land(carry[bit - 1] if bit else down[0])
        one, zero = w.branch(bit)
        for jump, change, to in ((one, -1, carry[bit]), (zero, 1, stop[bit])):
            w.land(jump)
            w.step(-1)
            w.add(bit, change)
            if to is not carry[-1]:
                w.step(1)
            w.jump(to)
    w.emit()
    w.emit()
    carry[-1].to = w.here - 1
    code = _lay(w, (0,) * size)
    limits = ExecutionLimits(max_steps=130 * 2**size)
    result = Language("Backstroke").run(code, limits=limits)
    assert result.error is None
    if size > 2:
        limits = ExecutionLimits(max_steps=90 * 2**size)
        short = Language("Backstroke").run(code, limits=limits)
        assert isinstance(short.error, ExecutionBudgetError)
