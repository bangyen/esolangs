"""Machines with two stacks in Taglate: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.taglate.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import REPORTING, Machine
from tests.support.two_stacks import as_stacks, check_stacks

#: ``t`` turns a symbol below 10 into the three of ``%0d``, and puts 47 symbols
#: before the queue and 13 after it.  These 13 and the first two of the 47 make five
#: groups of three.  The 0, from the ``//``, marks the end.
_GROWN = "tee" + "f" * 4 + "b" + "f" * 39
#: Each group becomes its sum, which is 133 for a 0 and more for any other.
_SUMS = "gyaegze" + "gyagzf"
#: Take the same from all until the first symbol, which was a 0, is one again.
_EVEN = "gyjgz"
#: The five are then 128, 158, 189, 188 and 188.  With the 0 that was first they
#: become 128 // 158, 189 - 188 and 1.
_PARTS = "dbfj"
#: Go on to the next 0.
_PAST = "gyegz"


class _Writer:
    """Emit commands on a ring of places, tracking which is in front.

    Each stack is a 0, its bits from the top as 1 and 2, and another 0.  The flags
    follow, each a 0 or 1.
    """

    def __init__(self, flags: int) -> None:
        self.out: list[str] = []
        self.places = 4 + flags
        self.front = 0

    def go(self, place: int) -> None:
        while self.front != place:
            self.out.append("e" + _PAST * (self.front in (0, 2)))
            self.front = (self.front + 1) % self.places

    def flip(self, state: int) -> None:
        """Change a state's flag."""
        self.go(4 + state)
        self.out.append("j")
        self.front = (self.front + 1) % self.places

    def push(self, stack: int, bit: int) -> None:
        """Make the stack's 0 the bit, after a new 0."""
        begin = 2 * stack
        self.go(begin)
        self.out.append(_GROWN + _SUMS + _EVEN + "e" + _PAST)
        self.front = begin + 1
        self.go(begin)
        self.out.append(_PARTS + _PAST)
        self.front = begin + 1
        self.go(begin)
        self.out.append("e" + ("a" if bit else "fe") + _PAST)
        self.front = begin + 1

    def pop(self, stack: int, states: list[int]) -> None:
        one, zero, none = states
        begin = 2 * stack

        def swap(old: int, new: int) -> None:
            """Change both flags, starting and ending at the top item.

            It may be 0 then, so the way there must not go past it.
            """
            self.out.append("j" + _PAST)
            self.front = begin + 1
            for state in sorted({old, new}) if old != new else ():
                self.flip(state)
            self.go(begin)
            self.out.append("e")

        self.flip(none)
        self.go(begin)
        self.out.append("egy")
        swap(none, zero)
        self.out.append("gy")
        swap(zero, one)
        self.out.append("gzf" + _PAST + "gz")
        self.front = begin + 1


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose queue ends with the first stack's 0 in front."""
    machine = as_stacks(machine[:-REPORTING], start)
    halt = len(machine)
    running = halt + 1
    w = _Writer(halt + 2)
    w.flip(0)
    w.flip(running)
    w.go(4 + running)
    w.out.append("gy")
    for state, (op, arg, *to) in enumerate(machine):
        w.go(4 + state)
        w.out.append("gy")
        w.flip(state)
        if op == "push":
            w.push(arg, to[1])
            w.flip(to[0])
        else:
            w.pop(arg, to)
        w.go(4 + state)
        w.out.append("gz")
    w.go(4 + halt)
    w.out.append("gy")
    w.flip(halt)
    w.flip(running)
    w.go(4 + halt)
    w.out.append("gz")
    w.go(4 + running)
    w.out.append("gz")
    w.go(0)
    return "\0" * w.places + "\n" + "".join(w.out)


def _run(code: str) -> str:
    """Return both stacks from the top, as a machine that reports them prints them."""
    machine = _Machine(code.splitlines(), ScriptedIO(""))
    while not machine.halted:
        if not machine.bulk():
            machine.step()
    _, first, _, second, *_ = "".join(map(str, machine.queue)).split("0")
    return (first + second).translate(str.maketrans("12", "01"))


@pytest.mark.medium
def test_compiled_machines_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        _run,
        final=lambda a, b: a[::-1] + b[::-1],
    )
