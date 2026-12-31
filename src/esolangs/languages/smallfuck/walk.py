"""Smallfuck that walks a state machine along one frame of tape an input.

A frame is a mark, one cell a state and the input's slot, where the input moves
from its own cell first. Frames are written rightward and walked leftward, so
the slots' order reads the last input first; one loop flips the next frame's
cell for the new state and clears the mark it stands on, and the frame past the
first input, at cell 2, is marked 0. Every state cell and slot is cleared on
the way, and the answer is copied to cell 0, where the pointer returns, so the
tape is 0 but for the answer.
The step's text is stored once: n=12 two adjacent ones, 916 -> 217 chars
(2026-12-26), 220 with the return, 238 with the marks cleared and the answer
on cell 0 (2026-12-30).
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at
from esolangs.generation.template import (
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)


def _go(at: int, to: int) -> str:
    return move_text(at, to, ">", "<")


def walk(table: str, n: int, used: list[int]) -> TemplateLayout | None:
    """Return the template walking from the last of the ``used`` inputs to the first.

    None for a constant or past the state cap.
    """
    if not used:
        return None
    first, passes = used[0], used[-1] + 1 - used[0]
    found = machine(read_at(table, [*range(used[-1], first - 1, -1)], n))
    if found is None:
        return None
    states = len(found.answers)
    bit, width = states + 1, states + 2

    # The inputs start on cells 0 to n - 1.  Each read one moves to its frame's
    # slot, the last first, so it lands past every input not yet moved; an
    # ignored one is cleared where it stands.
    slots = {first + frame: 2 + (frame + 1) * width + bit for frame in range(passes)}
    parts: list[TemplateToken] = [_go(0, n - 1)]
    for i in range(n - 1, -1, -1):
        if i in slots:
            hop = slots[i] - i
            parts.append("[*" + ">" * hop + "*" + "<" * hop + "]")
        else:
            parts.append("[*]")
        parts.append("<" * (i > 0))
    at = 0
    for frame in range(passes):
        base = 2 + (frame + 1) * width
        parts += [_go(at, base), "*"]
        at = base
    last = 2 + passes * width
    parts.append(_go(at, last + 1 + found.start) + "*" + _go(1 + found.start, 0))

    body = []
    at = 0
    for state in range(states):
        # A move no row makes may go anywhere.
        zero, one = (half[state] or 0 for half in found.moves)
        here, low, high = 1 + state, 1 + zero - width, 1 + one - width
        body.append(_go(at, here) + "[*" + _go(here, low) + "*")
        cursor = low
        if zero == one:
            # The slot is cleared unread.
            body.append(_go(low, bit) + "[*]")
            cursor = bit
        else:
            # On a 1 the flip moves from the zero move's cell to the one's.
            body.append(_go(low, bit) + "[*" + _go(bit, low) + "*")
            body.append(_go(low, high) + "*" + _go(high, bit) + "]")
            cursor = bit
        body.append(_go(cursor, here) + "]")
        at = here
    body.append(_go(at, -width))
    # Each pass clears the mark it stands on, which nothing after reads.
    parts.append("[*" + "".join(body) + "]")

    at = 0
    # The walk ends on the frame at cell 2.  The state's cell is cleared, and
    # copied to cell 0, the answer's, if it answers 1.
    for state, answer in enumerate(found.answers):
        here = 1 + state
        copy = _go(here, -2) + "*" + _go(-2, here) if answer else ""
        parts.append(_go(at, here) + "[*" + copy + "]")
        at = here
    parts.append(_go(at, -2))
    return layout_fragments(parts)
