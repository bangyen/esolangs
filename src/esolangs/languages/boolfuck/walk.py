"""Boolfuck that walks a state machine along one frame of tape an input.

A frame is a mark, one cell a state and an input cell.  One loop reads into
the input cell, dumps the byte's other seven bits on the spent mark and flips
the next frame's cell for the new state, so nothing is cleared behind it.
The step's text is stored once: n=12 two adjacent ones, 3,377 -> 180 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text
from esolangs.generation.machine import machine, ranked
from esolangs.generation.projection import essential_inputs, read_at

#: Reads a byte into a cell that is spent, leaving it 0 (bit 7 of 0/1 is 0).
_SKIP = ",,,,,,,,"


def _go(at: int, to: int) -> str:
    return move_text(at, to, ">", "<")


def walk(table: str, n: int) -> str | None:
    """Return the program, or None for a constant or past the state cap.

    Ignored inputs outside the essential span are read around the loop; a
    binary state was longer than unary or the lookup on every table priced
    (20 states: 2,296 to 1,871 chars; 52: 6,797 to 9,254, lookup 4,620).
    """
    used = essential_inputs(table, n)
    if not used:
        return None
    first, stop = used[0], used[-1] + 1
    found = machine(read_at(table, list(range(first, stop)), n))
    if found is None:
        return None
    moves, answers, start = ranked(found, lambda state: state)
    passes = stop - first
    states = len(answers)
    # The input cell sits after the states, near the next frame it feeds.
    bit, width = states + 1, states + 2

    # Marks from the last frame leftward, so the head ends on the first.
    head = ("+" + "<" * width) * (passes - 1) + "+"
    head += _go(0, 1 + start) + "+" + _go(1 + start, 0)

    body = [_go(0, bit) + "," + _go(bit, 0) + ",,,,,,,"]
    at = 0
    for state in range(states):
        zero, one = moves[0][state], moves[1][state]
        here, low, high = 1 + state, width + 1 + zero, width + 1 + one
        body.append(_go(at, here) + "[+" + _go(here, low) + "+")
        cursor = low
        if zero != one:
            # On a 1 the flip moves from the zero move's cell to the one's.
            body.append(_go(low, bit) + "[+" + _go(bit, low) + "+")
            body.append(_go(low, high) + "+" + _go(high, bit) + "]")
            cursor = bit
        body.append(_go(cursor, here) + "]")
        at = here
    body.append(_go(at, width))

    tail = []
    at = 0
    for state, answer in enumerate(answers):
        if answer:
            here = 1 + state
            tail.append(_go(at, here) + "[+" + _go(here, 0) + "+" + _go(0, here) + "]")
            at = here
    program = (
        _SKIP * first
        + head
        + "["
        + "".join(body)
        + "]"
        + _SKIP * (n - stop)
        + "".join(tail)
        + _go(at, 0)
        + ";[+];;;+;;+;;"
    )
    return program.lstrip("<>")
