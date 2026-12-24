"""BrainIf that walks a state machine with its line number as the state.

A state is a block of about six lines, whatever the inputs: it steps right,
reads, and jumps by the byte.  A 1 past the last input ends the walk.  The
answer is printed from the last byte, or for a 0 from the last '0' read, or a
climbed one: n=12 two adjacent ones, 2,380 -> 557 chars.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainif._assembly import _climb, _resolve

type _Moves = Mapping[int, tuple[int | None, int | None]]


def walk(table: str, n: int) -> str | None:
    """Return the walk, or None for a constant or past the state cap."""
    used = essential_inputs(table, n)
    if not used:
        return None
    # Leading ignored inputs are moves like any: a cell for them would sit
    # where the walk back looks for a '0'.
    passes = used[-1] + 1
    if (found := machine(read_at(table, list(range(passes)), n))) is None:
        return None
    lines = ["if 0 increment", "if 1 move left", *["if 0 move left"] * (passes - 1)]
    lines += _blocks(found)
    return _resolve(lines + _shown(table, found.answers, n - passes))


def _blocks(found: Machine) -> list[str]:
    """Return a block a state, each falling into the next where it can."""
    moves: _Moves = dict(enumerate(zip(*found.moves, strict=True)))
    order: dict[int, int] = {}
    waiting: list[int] = [found.start]
    while waiting:
        state: int | None = waiting.pop()
        while state is not None and state not in order:
            order[state] = len(order)
            new = [to for to in moves[state] if to is not None and to not in order]
            waiting += new[:-1]
            state = new[-1] if new else None
    states = [*order]
    lines = []
    for state, after in zip(states, [*states[1:], None], strict=True):
        lines += [f"@s{order[state]}", "if 48 move right", "if 49 move right"]
        lines.append("if 0 input")
        if (answer := found.answers[state]) is not None:
            lines.append(f"if 1 goto @a{int(answer)}")
        zero, one = moves[state]
        for byte, to in ((48, zero), (49, one)):
            if to is not None and to != after:
                lines.append(f"if {byte} goto @s{order[to]}")
    return lines


def _shown(table: str, answers: Collection[bool | None], ignored: int) -> list[str]:
    """Return the lines that print each answer, from the cell holding the 1."""
    tail = []
    if ignored:
        # Read past the 1, on the cell to its right, and step back onto it.
        again = ["if 48 increment", "if 49 input"] * (ignored - 1)
        tail += ["if 1 move right", "if 0 input", *again]
        tail += ["if 48 move left", "if 49 move left"]
    tail.append("if 1 move left")
    lines = []
    if True in answers:
        lines += ["@a1", *tail, "if 48 increment", "if 49 output"]
        lines.append("if 49 goto @done")
    if False in answers:
        # Only when the all-ones row answers 0 may there be no '0' to find.
        climb = _climb() if table[-1] == "0" else []
        lines += ["@a0", *tail, "@back", "if 49 move left", "if 49 goto @back"]
        lines += [*climb, "if 48 output"]
    return [*lines, "@done"]
