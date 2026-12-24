"""Monotonic Boolfuck that walks a state machine along one frame an input.

A frame is a flag, a read cell and its guard, one cell a state and as many
zero cells again.  One loop reads into the frame and sets the next frame's
cell for the new state; a bit cannot be cleared, so every pass is on new
cells.  Only the set state's test runs: it moves to a zero cell from which
the later tests' steps end on the next flag.  The step's text is stored once:
n=12 two adjacent ones, 2,425 -> 306 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import essential_inputs, read_at


def _go(at: int, to: int) -> str:
    return move_text(at, to, ">", "<")


def walk(table: str, n: int) -> str | None:
    """Return the program, or None for a constant or past the state cap."""
    used = essential_inputs(table, n)
    if not used:
        return None
    first, stop = used[0], used[-1] + 1
    found = machine(read_at(table, list(range(first, stop)), n))
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    passes, states = stop - first, len(answers)
    # Offsets from a frame's flag: read 1, guard 2, state s at 3 + s.
    width = 2 * states + 4

    def landing(state: int) -> int:
        # The tests after this one step the rest of the way to the next flag.
        return width - states + state

    def put(at: int, target: int, end: int) -> str:
        cell = width + 3 + target
        return _go(at, cell) + "1" + _go(cell, end)

    # A read into a set cell changes nothing, so ignored inputs use flags.
    head = "1" + "," * (8 * first) + ("<" * width + "1") * (passes - 1)
    head += _go(0, 3 + start) + "1" + _go(3 + start, 0)

    body = [">,>1,,,,,,,>"]
    for state in range(states):
        zero, one = moves[0][state], moves[1][state]
        here, end = 3 + state, landing(state)
        if zero == one:
            body.append("[" + put(here, zero, end) + "]>")
            continue
        # A 1 runs the first loop from the guard's right and ends one short;
        # a 0 meets the guard and runs the second.
        body.append(
            "["
            + _go(here, 1)
            + "[>>"
            + put(3, one, end - 1)
            + "]>["
            + put(2, zero, end)
            + "]]>"
        )

    # The answer's cell is right of the converged one, zero cells beyond it.
    tail = ["1" + "," * (8 * (n - stop))] if n > stop else []
    tail.append(">>>")
    for state, answer in enumerate(answers):
        here, end = 3 + state, landing(state)
        mark = _go(here, width + 1) + "1" + _go(width + 1, end)
        tail.append("[" + (mark if answer else _go(here, end)) + "]>")
    tail.append(">;>;;;1;;>;;")

    return head + "[" + "".join(body) + "]" + "".join(tail)
