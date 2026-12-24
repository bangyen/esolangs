"""Smallfuck that walks a state machine along one frame of tape an input.

A frame is a mark, one cell a state and the input's slot.  Frames are written
rightward and walked leftward, so the slots' order reads the last input
first; one loop flips the next frame's cell for the new state, and the frame
past the first input is marked 0 on the answer's cell.  The step's text is
stored once: n=12 two adjacent ones, 916 -> 212 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text
from esolangs.generation.machine import Machine, machine, ranked
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)

_SLOT = InputSlot(1, ("x", "*"))


def _go(at: int, to: int) -> str:
    return move_text(at, to, ">", "<")


def walk(table: str, n: int) -> TemplateLayout | None:
    """Return the template, or None for a constant or past the state cap."""
    used = essential_inputs(table, n)
    if not used:
        return None
    first, stop = used[0], used[-1] + 1
    found = machine(read_at(table, list(range(stop - 1, first - 1, -1)), n))
    if found is None:
        return None
    # Which way the states are numbered sets which moves are short.
    layouts = [_render(found, first, stop, n, sign) for sign in (1, -1)]
    return min(layouts, key=lambda layout: len(layout.source))


def _render(found: Machine, first: int, stop: int, n: int, sign: int) -> TemplateLayout:
    moves, answers, start = ranked(found, lambda state: sign * state)
    passes, states = stop - first, len(answers)
    bit, width = states + 1, states + 2

    # An ignored slot flips a cell no frame reaches: cell 0, or one past all.
    parts: list[TemplateToken] = [*(_SLOT,) * first, ">>"]
    for _ in range(passes):
        # From the last frame's base, or its input cell, to the next base.
        parts += [
            ">" * (width if len(parts) == first + 1 else 1),
            "*",
            ">" * bit,
            _SLOT,
        ]
    parts += [">", *(_SLOT,) * (n - stop), "<" * (bit + 1)]
    parts.append(_go(0, 1 + start) + "*" + _go(1 + start, 0))

    body = []
    at = 0
    for state in range(states):
        zero, one = moves[0][state], moves[1][state]
        here, low, high = 1 + state, 1 + zero - width, 1 + one - width
        body.append(_go(at, here) + "[*" + _go(here, low) + "*")
        cursor = low
        if zero != one:
            # On a 1 the flip moves from the zero move's cell to the one's.
            body.append(_go(low, bit) + "[*" + _go(bit, low) + "*")
            body.append(_go(low, high) + "*" + _go(high, bit) + "]")
            cursor = bit
        body.append(_go(cursor, here) + "]")
        at = here
    body.append(_go(at, -width))
    parts.append("[" + "".join(body) + "]")

    at = 0
    for state, answer in enumerate(answers):
        if answer:
            here = 1 + state
            parts.append(_go(at, here) + "[*" + _go(here, 0) + "*" + _go(0, here) + "]")
            at = here
    return layout_fragments(parts)
