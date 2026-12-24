"""Boolfuck that walks a state machine along one frame of tape an input.

A frame is a mark, one cell a state and an input cell.  One loop reads into
the input cell, dumps the byte's other seven bits on the spent mark and flips
the next frame's cell for the new state, so nothing is cleared behind it.
The step's text is stored once: n=12 two adjacent ones, 3,377 -> 180 chars.
Or two loops fill the frames first, two numbers' halves in step
(:mod:`esolangs.generation.held_frames`): n=12 a shared bit, 1,579 -> 304.
"""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.held_frames import frame_orders, frame_reads
from esolangs.generation.helpers import move_text
from esolangs.generation.machine import Machine, machine, ranked
from esolangs.generation.projection import essential_inputs, read_at

#: Reads a byte into a cell that is spent, leaving it 0 (bit 7 of 0/1 is 0).
_SKIP = ",,,,,,,,"


def _go(at: int, to: int) -> str:
    return move_text(at, to, ">", "<")


def walk(table: str, n: int) -> str | None:
    """Return the shortest walk, or None for a constant or past the state cap."""
    return min(walks(table, n), key=len, default=None)


def walks(table: str, n: int) -> Iterator[str]:
    """Yield a walk that reads as it goes, then those that hold the inputs.

    Ignored inputs outside the essential span are read around the loop; a
    binary state was longer than unary or the lookup on every table priced
    (20 states: 2,296 to 1,871 chars; 52: 6,797 to 9,254, lookup 4,620).
    """
    used = essential_inputs(table, n)
    if not used:
        return
    span = range(used[0], used[-1] + 1)
    before, after = _SKIP * span.start, _SKIP * (n - span.stop)
    for held, order in enumerate([[*range(len(span))], *frame_orders(len(span))]):
        if found := machine(read_at(table, [span[at] for at in order], n)):
            head, tail = _render(found, len(span), held)
            yield (before + head + after + tail).lstrip("<>")


def _render(found: Machine, passes: int, held: int) -> tuple[str, str]:
    """Return the loop and the answer; ``held`` is 0 to read in the loop."""
    moves, answers, start = ranked(found, lambda state: state)
    states = len(answers)
    # The input cell sits after the states, near the next frame it feeds.
    bit, width = states + 1, states + 2

    # Marks from the last frame leftward, so the head ends on the first.
    head = ("+" + "<" * width) * (passes - 1) + "+"
    body = [_go(0, bit) + "," + _go(bit, 0) + ",,,,,,,"]
    if held:
        # The other seven bits go to a state cell not yet set.
        read = _go(0, bit) + ",<,,,,,,,"
        head = frame_reads(passes, width, "+", read, bit - 1)[held - 1]
        body = []
    head += _go(0, 1 + start) + "+" + _go(1 + start, 0)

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
    shown = "".join(tail) + _go(at, 0) + ";[+];;;+;;+;;"
    return head + "[" + "".join(body) + "]", shown
