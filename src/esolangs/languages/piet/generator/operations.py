"""Piet commands, the lookup and sum command lists and the two-row strip."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cache

from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK, COLOURS

Change = tuple[int, int]
Pixel = tuple[int, int, int]


_INITIAL: Pixel = (255, 192, 192)

_PUSH = (0, 1)
_POP = (0, 2)
_ADD = (1, 0)
_SUBTRACT = (1, 1)
_MULTIPLY = (1, 2)
_DIVIDE = (2, 0)
_MODULO = (2, 1)
_NOT = (2, 2)
_GREATER = (3, 0)
_POINTER = (3, 1)
_DUPLICATE = (4, 0)
_ROLL = (4, 1)
_IN_NUMBER = (4, 2)
_OUT_NUMBER = (5, 1)


@dataclass(frozen=True)
class _Operation:
    """``size`` is the codel count; for ``_PUSH`` it is the pushed value."""

    change: Change
    size: int = 1


def _push(value: int) -> _Operation:
    return _Operation(_PUSH, value)


def _length(operations: Sequence[_Operation]) -> int:
    return sum(operation.size for operation in operations)


@cache
def _number(value: int) -> tuple[_Operation, ...]:
    """Push ``value`` by doubling, in blocks of four codels at most."""
    if value <= 4:
        return (_push(value),) if value else (_push(1), _Operation(_NOT))
    half = (*_number(value // 2), _Operation(_DUPLICATE), _Operation(_ADD))
    return (*half, _push(1), _Operation(_ADD)) if value % 2 else half


def _weighed(weights: Sequence[int]) -> list[_Operation]:
    """Read every input and leave the sum of the weights of the set ones.

    The first weight that is not 0 is positive.
    """
    operations: list[_Operation] = []
    started = False
    for weight in weights:
        operations.append(_Operation(_IN_NUMBER))
        if not weight:
            operations.append(_Operation(_POP))
            continue
        if abs(weight) > 1:
            operations += [*_number(abs(weight)), _Operation(_MULTIPLY)]
        if started:
            operations.append(_Operation(_ADD if weight > 0 else _SUBTRACT))
        started = True
    return operations


def _threshold(outputs: str, low: int) -> Iterator[list[_Operation]]:
    """Yield what turns a sum from ``low`` up into an output that changes once."""
    first = outputs.index("10"[int(outputs[0])])
    if outputs[0] in outputs[first:]:
        return
    if (at := first + low) > 0:
        shift = _number(at - 1)
    else:
        shift = (*_number(2 - at), _Operation(_ADD), _push(1))
    invert = [_Operation(_NOT)] * int(outputs[0])
    yield [*shift, _Operation(_GREATER), *invert]


def _repeated(outputs: str, low: int) -> Iterator[list[_Operation]]:
    """Yield what turns a sum into an output that one of its remainders sets apart."""
    size = next(
        p for p in range(1, len(outputs) + 1) if outputs.startswith(outputs[p:])
    )
    if size == len(outputs):
        return
    # Raised to 0 or more first: a remainder's sign is not relied on.
    raised = [*_number(-(low // size) * size), _Operation(_ADD)] if low else []
    remainder = [*raised, *_number(size), _Operation(_MODULO)]
    cycle = "".join(outputs[(value - low) % size] for value in range(size))
    for one in "10":
        if cycle.count(one) == 1:
            at = cycle.index(one)
            move = [*_number(at), _Operation(_SUBTRACT)] if at else []
            yield [*remainder, *move, *[_Operation(_NOT)] * (2 - int(one))]


def _sums(table: str, essential: list[int], inputs: int) -> Iterator[list[_Operation]]:
    """Yield the least signed sum of the inputs with each test that reads its output."""
    if (found := signed_sum(table, len(essential))) is None:
        return
    weights, low, outputs = found
    if weights[0] < 0:
        weights = tuple(-weight for weight in weights)
        low, outputs = 1 - low - len(outputs), outputs[::-1]
    placed = dict(zip(essential, weights, strict=True))
    reads = _weighed([placed.get(cell, 0) for cell in range(inputs)])
    for test in (*_threshold(outputs, low), *_repeated(outputs, low)):
        yield [*reads, *test, _Operation(_OUT_NUMBER)]


def _constant(bit: str, inputs: int) -> list[_Operation]:
    """Read every input, then subtract the last from itself, or push a 1."""
    operations = [_Operation(_IN_NUMBER), _Operation(_POP)] * (inputs - 1)
    operations.append(_Operation(_IN_NUMBER))
    one = [_push(1)]
    zero = [_Operation(_DUPLICATE), _Operation(_SUBTRACT)]
    return [*operations, *(one if bit == "1" else zero), _Operation(_OUT_NUMBER)]


def _programs(truth_table: str, inputs: int) -> list[list[_Operation]]:
    """Return the lookup's commands and then every sum's, or a constant's alone.

    Every input is read, but only the essential ones index the table.
    """
    essential = essential_inputs(truth_table, inputs)
    if not essential:
        return [_constant(truth_table[0], inputs)]
    table = read_at(truth_table, essential, inputs)
    return [_lookup(table, essential, inputs), *_sums(table, essential, inputs)]


def _reads(cells: range, essential: list[int]) -> list[_Operation]:
    """Read ``cells`` into a row number, MSB first, popping the ignored ones."""
    operations: list[_Operation] = []
    started = False
    for cell in cells:
        if cell not in essential:
            operations += [_Operation(_IN_NUMBER), _Operation(_POP)]
            continue
        if started:
            operations.append(_Operation(_DUPLICATE))
        operations.append(_Operation(_IN_NUMBER))
        if started:
            operations += [_Operation(_ADD)] * 2
        started = True
    return operations


#: A pair of rows is pushed as e in 1..4; row q of the pair is e // (q + 1) % 2.
_PAIRS = {"10": 1, "01": 2, "11": 3, "00": 4}


def _pairs(table: str) -> list[int]:
    """Return the pairs in the order pushed, the last first."""
    return [_PAIRS[table[i : i + 2]] for i in range(len(table) - 2, -1, -2)]


def _lookup(table: str, essential: list[int], inputs: int) -> list[_Operation]:
    """Push the pairs last first, then read one row's bit."""
    pairs = _pairs(table)
    return [*map(_push, pairs), *_select(len(pairs), essential, inputs)]


#: ``row + 1``, a copy, ``1`` and subtract, then roll: ``roll(row + 1, row)``.
#: The page's roll "rotates the top Y values on the stack up by X", so for any
#: Y > X it brings the value at depth X + 1 to the top.  Pair 0 is pushed last,
#: so pair ``row`` is at depth ``row + 1``.  One addition and one subtraction
#: keep the hue's parity, as :mod:`.lanes` needs.
_ROLL_ROW = (
    _push(1),
    _Operation(_ADD),
    _Operation(_DUPLICATE),
    _push(1),
    _Operation(_SUBTRACT),
    _Operation(_ROLL),
)


def _select(pairs: int, essential: list[int], inputs: int) -> list[_Operation]:
    """Roll one of the pairs up by row number, then print its bit.

    ``roll(row + 1, row)`` brings pair ``row`` to the top, so the number needs
    neither a sign nor an offset, nor a count of the pairs.  The last essential
    input is read only then, so no copy of the row number is kept.
    """
    last = essential[-1]
    operations = _reads(range(last), essential)
    if pairs > 1:
        operations += _ROLL_ROW
    operations += [
        _Operation(_IN_NUMBER),
        _push(1),
        _Operation(_ADD),
        _Operation(_DIVIDE),
        _push(2),
        _Operation(_MODULO),
    ]
    operations += _reads(range(last + 1, inputs), essential)
    return [*operations, _Operation(_OUT_NUMBER)]


def _next_colour(colour: Pixel, change: Change) -> Pixel:
    hue, lightness = COLOURS[colour]
    wanted = (hue + change[0]) % 6, (lightness + change[1]) % 3
    return next(
        pixel for pixel, coordinates in COLOURS.items() if coordinates == wanted
    )


def _price(operations: Sequence[_Operation]) -> tuple[int, int]:
    """Rank commands by strip width, then by count."""
    columns = sum((operation.size + 1) // 2 for operation in operations)
    return columns, len(operations)


def _blocks(operations: Sequence[_Operation]) -> tuple[list[list[Pixel]], Pixel]:
    """Return the commands as two rows of blocks and the colour after the last.

    Each block fills columns downward, so the top of its right column is its
    exit and touches the next block.  An odd block has black below that exit.
    """
    rows: list[list[Pixel]] = [[], []]
    colour = _INITIAL
    for operation in operations:
        size = operation.size
        rows[0] += [colour] * ((size + 1) // 2)
        rows[1] += [*[colour] * (size // 2), *[BLACK] * (size % 2)]
        colour = _next_colour(colour, operation.change)
    return rows, colour


def strip(operations: Sequence[_Operation]) -> Raster:
    """Lay the commands out as two rows of blocks, left to right.

    The halt is an L over the last command's black codel: both ends of its left
    column and of every other side face black or the edge, so no exit remains.
    """
    rows, colour = _blocks(operations)
    assert rows[1][-2:] == [BLACK, BLACK], "the halt needs two single-codel commands"
    rows[1][-1] = colour
    for row in rows:
        row.append(colour)
    return Raster(tuple(map(tuple, rows)))
