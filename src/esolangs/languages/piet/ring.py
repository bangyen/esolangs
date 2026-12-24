"""Piet ring: a jump table that turns on the stack, one ring of codels an input.

The table is a wheel on the stack with the state's own entries on top: a turn to
the next state for a 0, one for a 1, and the state's answer.  ``roll`` turns it by
a count, so the ring pushes the wheel's size, reads the input as the count, and
rolls that entry up; its value is the count of the turn that brings the next
state's entries up.

An input command past the end is ignored, which leaves the wheel's size on top.
That is no 0 or 1, and ``pointer`` then keeps the lane straight on, to the answer
and the halt.

The ring takes two rows: right along the upper, down, and back along the lower to
black, where the pointer turns up into the ring's first block.  No command is
needed at a bend.  The wheel's pushes stand before it as a strip.

Size:
    3S pushes for S states and about 40 codels, whatever the inputs: two adjacent
    ones, n=12: 78 codels.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from itertools import chain, combinations_with_replacement, pairwise

from esolangs.generation.machine import STATES, Machine, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.piet.generator.operations import (
    _DUPLICATE,
    _GREATER,
    _IN_NUMBER,
    _NOT,
    _OUT_NUMBER,
    _POINTER,
    _POP,
    _PUSH,
    _ROLL,
    Pixel,
    _blocks,
    _next_colour,
    _number,
    _Operation,
    _push,
)
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK, WHITE

#: The most codels the ring's blocks widen by to part two of a colour.
_SPARE = 5

#: Leave the lane down for a 0 or 1, and go straight on for the wheel's size.
_TEST = (
    _Operation(_IN_NUMBER),
    _Operation(_DUPLICATE),
    _push(1),
    _Operation(_GREATER),
    _Operation(_NOT),
    _Operation(_POINTER),
)
#: ``a b -> b a``.
_SWAP = (_push(2), _push(1), _Operation(_ROLL))

#: A codel's colour and its block.
type _Cell = tuple[Pixel, int]

_BLACK: _Cell = BLACK, -1


def ringed(table: str, n: int, beat: int) -> Raster | None:
    """Return the ring for ``table``, None from ``beat`` codels.

    None as well where no widening parts two blocks of a colour.
    """
    used = essential_inputs(table, n)
    # A state takes three columns at least.
    if not used or not (limit := min(STATES, beat // 6)):
        return None
    found = machine(read_at(table, [*range(used[0], n)], n), limit)
    if found is None:
        return None
    # The ring stops at the input's end, so it walks the ignored last inputs.
    ahead = [_Operation(_IN_NUMBER), _Operation(_POP)] * used[0]
    image = _draw([*ahead, *_wheel(found)], 3 * len(found.answers))
    return image if image is not None and 2 * len(image.rows[0]) < beat else None


def _wheel(found: Machine) -> list[_Operation]:
    """Return the pushes of the wheel, the start state's entries last."""
    count = len(found.answers)
    entries: list[int] = []
    for state in (*range(found.start, count), *range(found.start)):
        # A move no row makes goes where the state's other one does.
        made = [to for half in found.moves if (to := half[state]) is not None]
        for bit, to in enumerate((made[0], made[-1]) if made else (state, state)):
            entries.append((3 * (to - state) - bit) % (3 * count))
        entries.append(int(bool(found.answers[state])))
    return [push for entry in reversed(entries) for push in _number(entry)]


def _draw(pushes: Sequence[_Operation], size: int) -> Raster | None:
    """Return the pushes and the ring, widened until no two blocks merge."""
    blocks, colour = _blocks(pushes)
    strip = _numbered(blocks, pushes)
    if strip[1][-1] != _BLACK:
        # The pushes end over black, where the pointer turns the lane up.
        strip[0].append(strip[0][-1])
        strip[1].append(_BLACK)
    start = max(len(strip[0]) - 1, 0)
    upper = [*_number(size), *_TEST]
    #: Only a push counts its block's codels.
    wide = [at for at, command in enumerate(upper) if command.change != _PUSH]
    for spare in range(_SPARE + 1):
        for widened in combinations_with_replacement(wide, spare):
            ring = _ring(upper, size, colour, Counter(widened))
            if ring is None:
                continue
            rows = [strip[row] + ring[row] for row in (0, 1)]
            if not _merges(rows, start):
                return Raster(tuple(tuple(cell[0] for cell in row) for row in rows))
    return None


def _numbered(
    rows: list[list[Pixel]], commands: Sequence[_Operation]
) -> list[list[_Cell]]:
    """Return the blocks' codels, each with its command's place."""
    places = [
        at
        for at, command in enumerate(commands)
        for _ in range((command.size + 1) // 2)
    ]
    return [
        [
            _BLACK if cell == BLACK else (cell, at)
            for cell, at in zip(row, places, strict=True)
        ]
        for row in rows
    ]


def _ring(
    upper: Sequence[_Operation], size: int, first: Pixel, widened: Counter[int]
) -> list[list[_Cell]] | None:
    """Return the ring's two rows with the exit, None if the lower lane is longer.

    The turn down runs a command too: the roll.
    """
    lower = [_Operation(_DUPLICATE), *_number(size), *_SWAP, _Operation(_ROLL)]
    # Blocks are numbered from the strip's end down, below the black's.
    block, colour = -3, first
    top: list[_Cell] = []
    for at, command in enumerate(upper):
        top += [(colour, block)] * (command.size + widened[at])
        block, colour = block - 1, _next_colour(colour, command.change)
    # The pointer's block is the 2 of the exit, and the way down leaves its left.
    room = len(top) + 1
    top += [(colour, block)] * 2
    leaving = colour
    for change in (_PUSH, _ROLL, _OUT_NUMBER):
        block, leaving = block - 1, _next_colour(leaving, change)
        top.append((leaving, block))
    halt = top[-1]
    lane: list[_Cell] = []
    colour = _next_colour(colour, _ROLL)
    for command in lower:
        block -= 1
        lane += [(colour, block)] * command.size
        colour = _next_colour(colour, command.change)
    if colour != first:
        # The last command needs a block, and white parts it from the ring's first.
        lane.append((colour, block - 1))
        filler = WHITE, -2
        if len(lane) >= room:
            return None
    else:
        filler = lane[-1]
    if len(lane) > room:
        return None
    lane += [filler] * (room - len(lane))
    return [top, [*lane[::-1], _BLACK, _BLACK, halt, halt]]


def _merges(rows: list[list[_Cell]], start: int) -> bool:
    """Return whether two blocks of a colour touch from column ``start`` on."""
    upper, lower = rows[0][start:], rows[1][start:]
    pairs = chain(zip(upper, lower, strict=True), pairwise(upper), pairwise(lower))
    return any(one[0] == two[0] and one[1] != two[1] for one, two in pairs)
