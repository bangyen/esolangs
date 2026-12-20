"""Two-counter machines as one endless pass, where only the head's place branches.

A program is a row of ``<``, ``>``, ``0`` and ``1``, which move and write, and
``/``, which moves right if the bit under the head is 1.  It runs again and again.
``!`` marks where a halted machine has a 1 under the head.  The tape starts all 0.

A bit that is read becomes a shift of the head, by 0 or 1.  What is written next
lands on the variable or on a spare cell beside it, and then fixed cells bring the
heads together.  To follow the machine's head the shift grows to a whole block.
"""

from __future__ import annotations

from collections.abc import Sequence

from tests.support.counter_machine import Machine

#: A block is stretches of this many cells: a 1, then three variables of three
#: cells, of which the last holds the bit.  The first and last hold 0s instead.
_STRETCH = 10
_A, _B, _HOME, _MERGE, _RIGHT, _LEFT, _STAY, _STARTED = range(8)
#: The bits of a stack, whose other track tells where it ends.
_BITS = 8, 9
_STATES = 10

#: What to do on a bit: the write, if any, the move and the next state.
type _Action = tuple[int | None, int, int]
type _Rule = tuple[int, _Action, _Action]


def _rules(machine: Machine) -> list[_Rule]:
    """Return a machine of one head on tracks: what is read, then for 1 and for 0.

    Counter tracks hold a 1 at home and then as many as the value, or as a stack of
    :mod:`tests.support.two_stacks` has bits.  State ``j`` goes
    home to begin instruction ``j``.  The state after these has halted.
    """
    halt = len(machine)
    rules: list[_Rule] = [(_HOME, (None, 0, halt), (None, 0, halt))] * (halt + 1)
    for state, (op, arg, *to) in enumerate(machine):
        here = len(rules)
        rules[state] = (_HOME, (None, 0, here), (None, -1, state))
        if op == "inc":
            rules.append((arg, (None, 1, here), (1, 0, to[0])))
        elif op == "push":
            put = (to[1], 0, to[0])
            rules += [
                (arg, (None, 1, here), (1, 0, here + 1)),
                (_BITS[arg], put, put),
            ]
        elif op == "pop":
            take = [(0, 0, target) for target in to]
            rules += [
                (arg, (None, 1, here), (None, -1, here + 1)),
                (_HOME, (None, 0, to[2]), (None, 0, here + 2)),
                (_BITS[arg], (0, 0, here + 3), (None, 0, here + 4)),
                (arg, take[0], take[0]),
                (arg, take[1], take[1]),
            ]
        else:
            # Past the 1 at home, then past the others, and back by one.
            rules += [
                (_HOME, (None, 1, here + 1), (None, 1, here + 1)),
                (arg, (None, 1, here + 2), (None, 0, to[1])),
                (arg, (None, 1, here + 2), (None, -1, here + 3)),
                (arg, (0, 0, to[0]), (0, 0, to[0])),
            ]
    return rules


class _Writer:
    def __init__(self, variables: int) -> None:
        self.block = _STRETCH * (2 + -(-variables // 3))
        self.code: list[str] = []
        #: Where the leftmost head is.
        self.at = 0

    def cell(self, variable: int, block: int = 0) -> int:
        """Return the last cell of a variable."""
        stretch, place = divmod(variable, 3)
        return _STRETCH * (1 + stretch) + 3 * (place + 1) + self.block * block

    def go(self, to: int) -> None:
        self.code.append((">" if to > self.at else "<") * abs(to - self.at))
        self.at = to

    def write(self, to: int, bit: int) -> None:
        self.go(to)
        self.code.append(str(bit))

    def split(self, to: int) -> None:
        """Shift the heads that see a 1."""
        self.go(to)
        self.code.append("/")

    def merge(self) -> None:
        """Bring heads that are up to two cells apart to one place."""
        cell = self.cell(_MERGE)
        self.go(cell - 2)
        self.code.append("//")
        self.at = cell

    def fixed(self, block: int) -> None:
        """Write the cells of a block that never change."""
        start = block * self.block
        for cell in range(0, self.block, _STRETCH):
            self.write(start + cell, int(cell < self.block - _STRETCH))
            if cell == 0 or cell == self.block - _STRETCH:
                for more in range(1, _STRETCH):
                    self.write(start + cell + more, 0)
            elif cell == _STRETCH:
                for more in (2, 1):
                    self.write(self.cell(_MERGE, block) - more, 1)
                self.write(self.cell(_MERGE, block), 0)

    def grow(self) -> None:
        """Make a shift by one into a shift by a block."""
        for shift in range(1, self.block):
            # A 0 for the one, and ``shift`` further on a 1 for the other.
            left = self.block - shift
            self.go(left if left < _STRETCH else -1 - (shift - 1) % _STRETCH)
            self.code.append("/")


def lower(machine: Machine, start: Sequence[int]) -> str:
    """Return the program, which changes nothing once the machine has halted."""
    rules = _rules(machine)
    halt = len(machine)
    w = _Writer(_STATES + len(rules) + 1)
    for block in range(-2, 2):
        w.fixed(block)
    for block in (-1, 0):
        w.write(w.cell(_RIGHT, block), 0)
    w.write(w.cell(_LEFT), 0)
    # In the first pass the head is one cell left of where it is in the others.
    w.split(w.cell(_STARTED))
    w.write(w.cell(_STATES), 1)
    w.write(w.cell(_HOME), 1)
    for track, value in enumerate(start):
        for block in range(value + 1):
            w.write(w.cell(track, block), 1)
    w.merge()
    for block in (-1, 0, 1):
        w.write(w.cell(_STARTED, block), 1)
    w.go(w.cell(_STATES + halt))
    w.code.append("!")
    for state, (read, one, zero) in enumerate(rules):
        here = w.cell(_STATES + state)
        w.write(w.cell(read) - 1, 0)
        w.split(here)
        w.write(here - 1, 0)
        # The head is now 0, 1 or 2 cells on: not this state, or it reads 0 or 1.
        w.split(w.cell(read) - 1)
        for (bit, move, to), shift in ((zero, 1), (one, 2)):
            if bit is not None:
                w.write(w.cell(read) - shift, bit)
            w.write(w.cell(_STATES + to, move) - shift, 1)
            if move:
                w.write(w.cell(_RIGHT if move > 0 else _LEFT) - shift, 1)
        w.merge()
    # Go left by a block, and back unless the machine's head goes left.
    w.write(w.cell(_STAY), 1)
    w.split(w.cell(_LEFT))
    w.write(w.cell(_STAY) - 1, 0)
    w.merge()
    w.split(w.cell(_STAY))
    w.at += w.block
    w.grow()
    w.split(w.cell(_RIGHT))
    w.grow()
    w.go(0)
    return "".join(w.code)


def counters(machine: Machine, ones: set[int]) -> tuple[int, int]:
    """Return the counters from the places of the 1s after the halt."""
    w = _Writer(_STATES + len(_rules(machine)) + 1)
    first, second = (
        sum((one - w.cell(track)) % w.block == 0 for one in ones) - 1
        for track in (_A, _B)
    )
    return first, second


def stacks(machine: Machine, ones: set[int]) -> tuple[str, str]:
    """Return the two stacks from the places of the 1s after the halt, the top last."""
    w = _Writer(_STATES + len(_rules(machine)) + 1)
    first, second = (
        "".join(str(int(w.cell(_BITS[arg], nth + 1) in ones)) for nth in range(height))
        for arg, height in enumerate(counters(machine, ones))
    )
    return first, second
