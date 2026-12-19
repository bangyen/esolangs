"""Two-counter machines on a tape of bits, for languages with a loop on a cell.

From a home cell that stays 0, state flags lie to the left.  Counter 0 is a row
of 1s on cells 2, 4, 6, ..., counter 1 on cells 3, 5, 7, ....  So a row ends at
its first 0, and the cell before it, 0 or 1, is always 0.  Printing uses a cell
further left, with zeros around it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import NamedTuple

from tests.support.counter_machine import Machine


class Tape(NamedTuple):
    """How a language spells each action on a bit tape."""

    right: str
    left: str
    #: Make a 0 a 1, and a 1 a 0.
    set: str
    clear: str
    #: Loop while the cell is 1.
    open: str
    close: str
    #: Print a digit from a cell holding 0, with 8 more to its right.  Leave them 0.
    write: Callable[[int], str]


BRAINFUCK = Tape(
    ">", "<", "+", "-", "[", "]", lambda digit: "+" * (48 + digit) + "." + "[-]"
)


class _Writer:
    def __init__(self, tape: Tape) -> None:
        self.tape = tape
        self.code: list[str] = []
        self.at = 0

    def go(self, cell: int) -> None:
        move = self.tape.right if cell > self.at else self.tape.left
        self.code.append(move * abs(cell - self.at))
        self.at = cell

    def add(self, *parts: str) -> None:
        self.code += parts

    def flag(self, cell: int, *, on: bool) -> None:
        self.go(cell)
        self.add(self.tape.set if on else self.tape.clear)

    def seek(self, move: str) -> None:
        """Move two cells at a time to the first 0."""
        self.add(self.tape.open, move * 2, self.tape.close)


def lower(machine: Machine, start: Sequence[int], tape: Tape) -> str:
    """Return the machine's program, which starts and ends on a fixed cell."""
    w = _Writer(tape)
    halt = len(machine)
    running = -halt - 2
    scratch = running - 9

    def flag(state: int) -> int:
        return -state - 1

    # Leave room for a tape that has a left end.
    w.add(tape.right * -scratch)
    for counter, value in enumerate(start):
        for nth in range(value):
            w.flag(2 + counter + 2 * nth, on=True)
    w.flag(flag(0), on=True)
    w.flag(running, on=True)
    w.add(tape.open)
    for state, (op, arg, *to) in enumerate(machine):
        w.go(flag(state))
        w.add(tape.open)
        w.flag(flag(state), on=False)
        if op == "out":
            w.go(scratch)
            w.add(tape.write(arg))
            w.flag(flag(to[0]), on=True)
        else:
            first = 2 + arg
            if op == "inc":
                w.go(first)
                w.seek(tape.right)
                w.add(tape.set)
            else:
                w.flag(flag(to[1]), on=True)
                w.go(first)
                w.add(tape.open)
                w.seek(tape.right)
                w.add(tape.left * 2, tape.clear, tape.left * 2)
                w.seek(tape.left)
                w.at = arg
                w.flag(flag(to[1]), on=False)
                w.flag(flag(to[0]), on=True)
                # Leave on the row's first 0, as when the loop is skipped.
                w.go(first)
                w.seek(tape.right)
                w.add(tape.close)
            w.add(tape.left * 2)
            w.seek(tape.left)
            w.at = arg
            if op == "inc":
                w.flag(flag(to[0]), on=True)
        w.go(flag(state))
        w.add(tape.close)
    w.go(flag(halt))
    w.add(tape.open)
    w.flag(flag(halt), on=False)
    w.flag(running, on=False)
    w.go(flag(halt))
    w.add(tape.close)
    w.go(running)
    w.add(tape.close)
    return "".join(w.code)
