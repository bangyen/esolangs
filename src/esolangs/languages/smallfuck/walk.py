"""Smallfuck that walks a state machine along one frame of tape an input.

A frame is a mark, one cell a state and the input's slot.  Frames are written
rightward and walked leftward, so the slots' order reads the last input
first; one loop flips the next frame's cell for the new state, and the frame
past the first input is marked 0 on the answer's cell.  The step's text is
stored once: n=12 two adjacent ones, 916 -> 204 chars.

So two numbers in halves cost a state a value of one, unless the slots of the
halves take alternate frames: n=12 a shared bit 1,531 -> 346.
"""

from __future__ import annotations

from collections.abc import Iterator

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
    """Return the shortest template, or None for a constant or past the state cap."""
    return min(walks(table, n), key=lambda layout: len(layout.source), default=None)


def walks(table: str, n: int) -> Iterator[TemplateLayout]:
    """Yield the walk from the last input, then the one with halves in step."""
    used = essential_inputs(table, n)
    if not used:
        return
    first, stop = used[0], used[-1] + 1
    passes = stop - first
    # The first half fills every second frame, and the second those before them.
    half = passes // 2
    step = [2 * at + 1 for at in range(half)] + [2 * at for at in range(passes - half)]
    for frames in ([*range(passes)], step)[: 1 + (passes > 2)]:
        order = sorted(range(passes), key=frames.__getitem__, reverse=True)
        found = machine(read_at(table, [first + at for at in order], n))
        if found:
            # Which way the states are numbered sets which moves are short.
            layouts = [_render(found, first, frames, n, sign) for sign in (1, -1)]
            yield min(layouts, key=lambda layout: len(layout.source))


def _render(
    found: Machine, first: int, frames: list[int], n: int, sign: int
) -> TemplateLayout:
    """Return the template whose inputs after ``first`` go in ``frames``."""
    moves, answers, start = ranked(found, lambda state: sign * state)
    passes, states = len(frames), len(answers)
    bit, width = states + 1, states + 2

    # An ignored slot flips a cell no frame reaches: cell 0, or one past all.
    parts: list[TemplateToken] = [*(_SLOT,) * first]
    at = 0
    for frame, after in zip(frames, [None, *frames], strict=False):
        base = 2 + (frame + 1) * width
        if after is not None and frame < after:
            # The marks set so far lead back to the zero before the first.
            parts.append(f"{_go(at, at - bit)}[{'<' * (2 * width)}]")
            at = 2
        parts += [_go(at, base), "*", ">" * bit, _SLOT]
        at = base + bit
    last = 2 + passes * width
    if stop := n - first - passes:
        parts += [_go(at, last + width), *(_SLOT,) * stop]
        at = last + width
    parts.append(_go(at, last + 1 + start) + "*" + _go(1 + start, 0))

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
