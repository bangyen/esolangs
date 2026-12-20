"""Two-counter machines as loops over named variables.

A variable holds an integer of at least 0.  The program only adds 1, takes 1
from a positive variable, loops while a variable is positive, and prints digits.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import NamedTuple

from tests.support.counter_machine import Machine


class Words(NamedTuple):
    """How a language spells each action on variable number ``v``."""

    inc: Callable[[int], str]
    dec: Callable[[int], str]
    #: Loop while the variable is positive.
    open: Callable[[int], str]
    close: Callable[[int], str]
    write: Callable[[int], str]


def variables(machine: Machine) -> int:
    """Return how many variables the machine's program uses."""
    return len(machine) + 5


def lower(machine: Machine, start: Sequence[int], words: Words) -> str:
    """Return the machine's program; every variable starts at 0."""
    inc, dec, begin, end, write = words
    halt = len(machine)
    zero, spare, running, flags = 2, 3, 4, 5

    def flag(state: int) -> int:
        # Halting clears the run flag, so it needs no flag of its own.
        return flags + state

    def enter(state: int) -> str:
        return dec(running) if state == halt else inc(flag(state))

    code = [inc(c) * value for c, value in enumerate(start)]
    code += [inc(running), enter(0), begin(running)]
    for state, (op, arg, *to) in enumerate(machine):
        code += [begin(flag(state)), dec(flag(state))]
        if op == "out":
            code += [write(arg), enter(to[0])]
        elif op == "inc":
            code += [inc(arg), enter(to[0])]
        else:
            code += [
                inc(zero),
                # A positive counter: take 1 and move the rest, so as to leave.
                begin(arg) + dec(arg) + dec(zero) + enter(to[0]),
                begin(arg) + dec(arg) + inc(spare) + end(arg) + end(arg),
                begin(spare) + dec(spare) + inc(arg) + end(spare),
                begin(zero) + dec(zero) + enter(to[1]) + end(zero),
            ]
        code.append(end(flag(state)))
    return "".join([*code, end(running)])
