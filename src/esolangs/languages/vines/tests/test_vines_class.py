"""Halting in Vines is EXPSPACE-complete: docs/proofs/halting-cost.md.

A generation is a circuit of NORs.  Vines that only meet in one gadget need no wires
between gadgets: each writes its value in a cell, and those further up read it.
"""

from __future__ import annotations

import pytest

from esolangs.languages.vines.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.ring_machine import Ring, cases, endless

#: A constant, or the cell that holds a value.
type _Value = int | str


class _Gadget:
    """Vines side by side, which go up from the ground a row at a time."""

    def __init__(self, seeds: list[int]) -> None:
        self.seeds = seeds
        self.at = list(range(len(seeds)))
        self.rows: list[dict[int, str]] = []

    def grow(self, **changes: str) -> None:
        """Go up by ``|``, but the first vine by this character and its leaves."""
        first = self.at[0]
        row = dict.fromkeys(self.at, "|")
        for place, char in changes.items():
            row[first + {"left": -1, "here": 0, "right": 1}[place]] = char
        self.rows.append(row)

    def close(self, vine: int) -> None:
        """Bring a vine, and all to its right, next to the one on its left."""
        while self.at[vine] > self.at[vine - 1] + 1:
            row = dict.fromkeys(self.at[:vine], "|")
            self.at[vine:] = [at - 1 for at in self.at[vine:]]
            self.rows.append(row | dict.fromkeys(self.at[vine:], "\\"))

    def point(self, vine: int, digits: int) -> None:
        """Append the values of the next vines to this one's address."""
        for _ in range(digits):
            self.close(vine + 1)
            del self.at[vine + 1]
            self.rows.append(dict.fromkeys(self.at, "|") | {self.at[vine]: "^"})

    def read(self, vine: int) -> None:
        self.rows.append(dict.fromkeys(self.at, "|") | {self.at[vine]: "*"})

    def join(self) -> None:
        """Make the first two vines one with the NOR of both."""
        self.close(1)
        self.rows.append(dict.fromkeys(self.at, "|") | {self.at[0]: "/"})
        del self.at[0]


class _Circuit:
    """Gadgets in levels: one reads only what those on lower levels write."""

    def __init__(self, digits: int) -> None:
        self.digits = digits
        self.cells: dict[str, int] = {}
        self.level: dict[str, int] = {}
        self.gadgets: list[tuple[int, _Gadget]] = []

    def cell(self, name: str) -> list[_Value]:
        """Return the address, as digits of which the first is 0."""
        at = self.cells.setdefault(name, len(self.cells))
        assert at < 16 ** (self.digits - 1)
        return [at // 16**k % 16 for k in reversed(range(self.digits))]

    def gadget(self, name: str, values: list[_Value], level: int = 0) -> _Gadget:
        """Return vines that hold these values, on the lowest level for that."""
        seeds: list[_Value] = []
        for value in values:
            seeds += [0, *self.cell(value)] if isinstance(value, str) else [value]
        gadget = _Gadget([seed for seed in seeds if isinstance(seed, int)])
        for vine, value in enumerate(values):
            if isinstance(value, str):
                gadget.point(vine, self.digits)
                gadget.read(vine)
                level = max(level, self.level.get(value, 0) + 1)
        self.level[name] = level
        self.gadgets.append((level, gadget))
        return gadget

    def keep(self, gadget: _Gadget) -> None:
        """Write the first vine's value at the address that the others hold."""
        gadget.grow(here="q")
        gadget.point(0, self.digits)
        gadget.grow(here="@")

    def nor(self, one: _Value, other: _Value, *, shift: int = 0, into: str = "") -> str:
        """Return the cell with the NOR, moved by ``shift`` bits to the left."""
        name = into or f"value {len(self.cells)}"
        if isinstance(other, int):
            one, other = other, one
        level = max(self.level.values()) + 1 if into else 0
        gadget = self.gadget(name, [one, other, *self.cell(name)], level)
        gadget.join()
        for _ in range(abs(shift)):
            if shift > 0:
                gadget.grow(left="<")
            else:
                gadget.grow(right=">")
        self.keep(gadget)
        return name

    def invert(self, value: _Value) -> str:
        return self.nor(0, value)

    def either(self, values: list[str]) -> _Value:
        if not values:
            return 0
        first, *rest = values
        for value in rest:
            first = self.invert(self.nor(first, value))
        return first

    def draw(self) -> str:
        high = max(level for level, _ in self.gadgets)
        tall = [
            max(len(g.rows) for at, g in self.gadgets if at == level)
            for level in range(1, high + 1)
        ]
        cells: dict[tuple[int, int], str] = {}
        ground = {2 + k: char for k, char in enumerate("1" + "0" * (self.digits - 1))}
        # These are the size of the memory, as their vines lean to the left.
        cells |= {(0, at - 1): "\\" for at in ground}
        left = 4 + self.digits
        for level, gadget in self.gadgets:
            ground |= {left + k: f"{seed:X}" for k, seed in enumerate(gadget.seeds)}
            start = 1 + sum(tall[: level - 1])
            for k in range(len(gadget.seeds)):
                cells |= {(row, left + k): "|" for row in range(start)}
            for row, chars in enumerate(gadget.rows, start):
                cells |= {(row, left + at): char for at, char in chars.items()}
            left += len(gadget.seeds) + 2
        rows = [[" "] * left for _ in range(1 + sum(tall))]
        for (row, at), char in cells.items():
            rows[-1 - row][at] = char
        lines = ["".join(row).rstrip() for row in rows]
        return "\n".join([*lines, "".join(ground.get(k, " ") for k in range(left))])


def compile_ring(ring: Ring, size: int) -> tuple[str, int]:
    """Return a program for a ring of ``16**size`` cells, and where that starts.

    The head's place has ``size`` digits, and each state a cell.  The one of the first
    state is upside down, as all cells start at 0.
    """
    digits = max(3, size + 1)
    c = _Circuit(digits)
    head = [f"head {k}" for k in range(size)]
    cell: list[_Value] = [1, *[0] * (digits - 1 - size), *reversed(head)]
    states = [f"state {k}" for k in range(len(ring))]
    for name in (*head, *states):
        c.cell(name)
    off = [states[0], *map(c.invert, states[1:])]
    on = [c.invert(states[0]), *states[1:]]
    gadget = c.gadget("bit", [0, *cell, *c.cell("bit")])
    gadget.point(0, digits)
    gadget.read(0)
    c.keep(gadget)
    bits = [c.invert("bit"), "bit"]
    steps = [
        (c.nor(off[k], bits[1 - bit]), *branch)
        for k, branches in enumerate(ring)
        for bit, branch in enumerate(branches)
    ]
    runs = c.either(on)
    kept = c.nor(runs, bits[0])
    write = c.either([kept, *(step for step, bit, _ in steps if bit)])
    gadget = c.gadget("ring", [write, *cell])
    c.keep(gadget)
    # The head goes on by 1 if the machine still runs.
    carry = c.nor(c.invert(runs), 14)
    moved = []
    for name in head:
        zeros, rest = c.invert(name), c.invert(carry)
        for _ in range(3):
            rest = c.nor(carry, c.nor(zeros, rest, shift=1))
        both, neither = c.nor(zeros, rest), c.nor(name, c.invert(rest))
        moved.append(c.invert(c.nor(both, neither)))
        carry = c.nor(zeros, rest, shift=-3)
    later = [
        c.either([step for step, _, to in steps if to == k]) for k in range(len(ring))
    ]
    later = [later[0], *map(c.invert, later[1:])]
    end = max(c.level.values())
    for name, value in zip([*head, *states], [*moved, *later], strict=True):
        c.level["end"] = end
        c.nor(value, 0, into=name)
        c.level[name] = 0
    return c.draw(), 16 ** (digits - 1)


@pytest.mark.medium
def test_every_ring_machine_compiles() -> None:
    for ring, cells in cases(16, 6, least=20, cap=40):
        code, start = compile_ring(ring, 1)
        machine = _Machine(code, ScriptedIO(""))
        while not machine.halted:
            machine.step()
        assert [machine.cells.get(start + k, 0) // 15 for k in range(16)] == cells


@pytest.mark.medium
def test_the_head_carries() -> None:
    """The second digit of the place moves after 16 steps."""
    code, start = compile_ring([((1, 0), (1, 1))], 2)
    machine = _Machine(code, ScriptedIO(""))
    while machine.generation < 40:
        machine.step()
    cells = [machine.cells.get(start + k, 0) // 15 for k in range(256)]
    assert cells == [1] * 40 + [0] * 216


@pytest.mark.medium
def test_an_endless_ring_machine_runs_on() -> None:
    machine = _Machine(compile_ring(endless(16), 1)[0], ScriptedIO(""))
    while machine.generation < 40:
        machine.step()
        assert not machine.halted
