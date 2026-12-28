"""The lookup on three lanes a codel high, right, left and right again.

Pushing, duplicating, popping and negating keep the hue's parity, so lanes side by
side take opposite ones and no two blocks merge.  Only the few codels of the ends
can clash; the ending moves until none does.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.projection import read_at
from esolangs.languages.piet.generator.operations import (
    _DUPLICATE,
    _INITIAL,
    _MULTIPLY,
    _NOT,
    _POINTER,
    _POP,
    Pixel,
    _length,
    _next_colour,
    _Operation,
    _pairs,
    _push,
    _select,
)
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK

#: Two codels that only move the colour on.
_SHIFT = [_Operation(_DUPLICATE), _Operation(_POP)]
#: Start a lane: multiplying by one flips the hue's parity.  The shift is there
#: as a push of 1 right after a turn matches the block above it.
_START = [*_SHIFT, _push(1), _Operation(_MULTIPLY)]
#: Codels spare for the ending to move in: about one place in seven fits.
_SPARE = 12
#: How many widths to try.
_TRIES = 16


def _turn(quarters: int) -> list[_Operation]:
    """Turn twice by ``quarters``: at the corner, and once past it."""
    pointer = _Operation(_POINTER)
    return [_push(quarters), _Operation(_DUPLICATE), pointer, pointer]


def _entries(pairs: list[int]) -> list[_Operation]:
    """Push the pairs, a repeated one by duplicating it."""
    operations = []
    before = None
    for pair in pairs:
        if pair == before:
            operations.append(_Operation(_DUPLICATE))
        elif pair == 4:
            # 4 and 0 read alike.
            operations += [_push(1), _Operation(_NOT)]
        else:
            operations.append(_push(pair))
        before = pair
    return operations


def _pad(length: int) -> list[_Operation]:
    """Return ``length`` codels that do nothing; one alone cannot."""
    return [_push(length - 1), _Operation(_POP)] if length else []


def _paint(
    operations: Sequence[_Operation], colour: Pixel
) -> tuple[list[Pixel], Pixel]:
    row: list[Pixel] = []
    for operation in operations:
        row += [colour] * operation.size
        colour = _next_colour(colour, operation.change)
    return row, colour


def _fill(
    operations: list[_Operation], at: int, room: int
) -> tuple[list[_Operation], int]:
    """Take operations from ``at`` that fill ``room`` codels, padded to its end."""
    first = at
    while at < len(operations) and operations[at].size <= room:
        room -= operations[at].size
        at += 1
    if room == 1:
        at -= 1
        room += operations[at].size
    return [*operations[first:at], *_pad(room)], at


def _ending(tail: list[_Operation], room: int) -> Iterator[list[_Operation]]:
    """Yield ``tail`` at each place in ``room`` codels, in three colourings."""
    room -= _length(tail)
    for shift in range(3):
        for before in range(room - 2 * shift + 1):
            after = room - 2 * shift - before
            if 1 not in (before, after):
                yield [*_SHIFT * shift, *_pad(before), *tail, *_pad(after)]


def laned(
    table: str, essential: list[int], inputs: int, below: int | None = None
) -> Raster | None:
    """Return the lookup of ``table``, over the essential inputs, on three lanes.

    ``None`` where no layout tried keeps the ends apart, or where none could
    take fewer than ``below`` codels.  Duplicating repeated pairs can leave none
    at any width where pushing them all has one (n=6 prime: 141 codels, against
    166 on the strip, 2026-12-26), so both are laid out.
    """
    pairs = _pairs(read_at(table, essential, inputs))
    tail = _select(len(pairs), essential, inputs)
    pushed = [operation for pair in pairs for operation in _entries([pair])]
    found = (
        _lanes(entries, tail)
        for entries in (_entries(pairs), pushed)
        if below is None or 3 * (_least(entries, tail) + 3) < below
    )
    return min(filter(None, found), key=lambda it: len(it.rows[0]), default=None)


def _least(entries: list[_Operation], tail: list[_Operation]) -> int:
    """The narrowest lane tried; the image is three codels wider."""
    turns = [*_turn(1), *_START, *_turn(3), *_START]
    return (_length([*entries, *tail, *turns]) + _SPARE) // 3 + 1


def _lanes(entries: list[_Operation], tail: list[_Operation]) -> Raster | None:
    """Return the pushes and the lookup's end on the narrowest lanes, if any."""
    least = _least(entries, tail)
    for width in range(least, least + _TRIES):
        first, at = _fill(entries, 0, width - _length(_turn(1)))
        second, at = _fill(entries, at, width - _length([*_START, *_turn(3)]))
        top, colour = _paint([*first, *_turn(1)], _INITIAL)
        middle, colour = _paint([*_START, *second, *_turn(3)], colour)
        begun, colour = _paint([*_START, *entries[at:]], colour)
        middle.reverse()
        if _touch(top, middle) or _touch(begun, middle):
            continue
        # The last lane runs two codels past the others, to the halt.
        for ending in _ending(tail, width + 2 - len(begun)):
            end, halt = _paint(ending, colour)
            if _touch(end, middle[len(begun) :]):
                continue
            # The halt's left end faces black, and every other side the edge.
            return Raster(
                (
                    (*top, BLACK, BLACK, BLACK),
                    (*middle, BLACK, halt, halt),
                    (*begun, *end, halt),
                )
            )
    return None


def _touch(row: list[Pixel], other: list[Pixel]) -> bool:
    """Whether two rows share a colour in a column."""
    return any(a == b for a, b in zip(row, other, strict=False))
