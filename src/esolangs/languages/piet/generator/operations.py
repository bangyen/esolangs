"""Piet commands, the lookup's command list and the two-row strip that draws it.

A constant half is not folded ([ablations.halved_lookup]).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import chain
from math import gcd, isqrt

from esolangs.generation.lookup import exceptional_row
from esolangs.generation.projection import (
    InputProjection,
    SignedSum,
    counted_lookup,
    essential_inputs,
    read_at,
    signed_sum,
    split_chains,
)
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
#: The values a command of :func:`_number` adds to the stack.
_NET = {_PUSH: 1, _DUPLICATE: 1, _ADD: -1, _MULTIPLY: -1, _NOT: 0}


@dataclass(frozen=True)
class _Operation:
    """``size`` is the codel count; for ``_PUSH`` it is the pushed value."""

    change: Change
    size: int = 1


def _push(value: int) -> _Operation:
    return _Operation(_PUSH, value)


@cache
def _number(value: int, literal: int | None = None) -> tuple[_Operation, ...]:
    """Push ``value``: a block, or doubling and squaring where that is narrower.

    No block passes ``literal`` codels, when given (four at least).
    """
    if value <= 4:
        return (_push(value),) if value else (_push(1), _Operation(_NOT))
    half = [*_number(value // 2, literal), _Operation(_DUPLICATE), _Operation(_ADD)]
    if value % 2:
        half += [_push(1), _Operation(_ADD)]
    found = [tuple(half)]
    if (root := isqrt(value)) ** 2 == value:
        square = (_Operation(_DUPLICATE), _Operation(_MULTIPLY))
        found.append((*_number(root, literal), *square))
    if literal is None or value <= literal:
        found.append((_push(value),))
    return min(found, key=_price)


def _literal_product(
    table: str, essential: list[int], inputs: int, *, summed: bool = False
) -> list[_Operation] | None:
    """Return a conjunction or its complement, consuming inputs in order.

    ``summed`` adds the literals that fail instead of multiplying the ones
    that hold, then ``not``: a literal costs 2 codels when it is 0 here and
    when it is 1 there, so the cheaper polarity of the two is kept.

    One-hot and one-cold tables: the raster area (3 rows x width, codels)
    is 97.0% / 95.5% smaller than the lookup at n=8 (10 tables each).
    Seeding with the first literal and reading from the entry block cut n=8
    strips from 39,168 to 34,560 codels (-11.76%, all 512 such tables).
    """
    found = exceptional_row(table)
    if found is None:
        return None
    row, invert = found
    literals = {
        cell: (row >> (len(essential) - position - 1)) & 1
        for position, cell in enumerate(essential)
    }
    if summed and not essential:
        return None
    operations = [] if essential else [_push(1)]
    for cell in range(inputs):
        operations.append(_Operation(_IN_NUMBER))
        if cell not in literals:
            operations.append(_Operation(_POP))
            continue
        if literals[cell] == (1 if summed else 0):
            operations.append(_Operation(_NOT))
        if cell != essential[0]:
            operations.append(_Operation(_ADD if summed else _MULTIPLY))
    if summed:
        operations.append(_Operation(_NOT))
    if invert:
        operations.append(_Operation(_NOT))
    operations.append(_Operation(_OUT_NUMBER))
    return operations


def _period(outputs: str) -> int:
    """Return the least shift that keeps ``outputs``, or their length."""
    return next(
        p for p in range(1, len(outputs) + 1) if outputs.startswith(outputs[p:])
    )


def _weighted_reads(weights: list[int], literal: int | None) -> list[_Operation]:
    """Read every input and leave the sum of the weights of the set ones.

    The first weight that is not 0 is positive.  The sum is held divided by
    the gcd of the weights read so far, so inputs of one weight side by side
    cost one multiplication between them, not one an input.
    """
    operations: list[_Operation] = []
    scale = 0
    for weight in weights:
        common = gcd(scale, weight)
        if scale > common:
            operations += [*_number(scale // common, literal), _Operation(_MULTIPLY)]
        operations.append(_Operation(_IN_NUMBER))
        if not weight:
            operations.append(_Operation(_POP))
        elif scale:
            if abs(weight) > common:
                factor = _number(abs(weight) // common, literal)
                operations += [*factor, _Operation(_MULTIPLY)]
            operations.append(_Operation(_ADD if weight > 0 else _SUBTRACT))
        scale = common
    return operations


def _tests(outputs: str, low: int, literal: int | None) -> Iterator[list[_Operation]]:
    """Yield commands turning a number from ``low`` up into its output.

    A threshold, one number told from the rest, or a bit that is the answer.
    """
    for one in "10":
        invert = [_Operation(_NOT)] if one == "0" else []
        first = outputs.index(one)
        at = first + low
        if outputs == "01" and one == "1" and not low:
            yield []
        elif first and outputs.count(one) == len(outputs) - first:
            if at > 0:
                yield [*_number(at - 1, literal), _Operation(_GREATER), *invert]
            else:
                shift = [*_number(2 - at, literal), _Operation(_ADD), _push(1)]
                yield [*shift, _Operation(_GREATER), *invert]
        elif outputs.count(one) == 1:
            move = _Operation(_SUBTRACT if at > 0 else _ADD)
            shift = [*_number(abs(at), literal), move] if at else []
            yield [*shift, _Operation(_NOT), *invert]


def _counts(
    table: str, essential: list[int], inputs: int, literal: int | None
) -> Iterator[list[_Operation]]:
    """Yield the counts of both weighings: least signed weights, a digit a class.

    The least weight is not always the cheapest: 0101011001101000 counts in
    25 columns by the first (-2, -2, -2, 1) and 24 by the second (2, 2, 2, 1).
    """
    m = len(essential)
    if signed := signed_sum(table, m):
        yield from _count(signed, essential, inputs, literal)
    if classed := counted_lookup(InputProjection(m, tuple(range(m)), table).weighted()):
        weights, outputs = classed
        yield from _count(SignedSum(weights, 0, outputs), essential, inputs, literal)


def _count(
    found: SignedSum, essential: list[int], inputs: int, literal: int | None
) -> Iterator[list[_Operation]]:
    """Yield a weighted sum of the inputs and what reads its output.

    The outputs by sum are pushed last first, a column each, 0 as 2, and
    rolled up by it as :func:`_lookup`'s pairs; ``roll`` reduces it modulo
    their number, below 0 too, so a period needs no command.  Or the sum is
    tested, as it is and modulo the period.
    """
    weights, low, outputs = found
    if weights[0] < 0:
        weights = tuple(-weight for weight in weights)
        low, outputs = 1 - low - len(outputs), outputs[::-1]
    placed = dict(zip(essential, weights, strict=True))
    reads = _weighted_reads([placed.get(cell, 0) for cell in range(inputs)], literal)
    size = _period(outputs)
    # The whole table too: 48 is fewer commands than its period 47.
    for depth in sorted({size, len(outputs)}):
        residues = "".join(outputs[(value - low) % depth] for value in range(depth))
        yield [
            *(_push(1 if bit == "1" else 2) for bit in reversed(residues)),
            *_number(depth, literal),
            *reads,
            _Operation(_ROLL),
            _push(2),
            _Operation(_MODULO),
            _Operation(_OUT_NUMBER),
        ]
    for test in _tests(outputs, low, literal):
        yield [*reads, *test, _Operation(_OUT_NUMBER)]
    if size < len(outputs):
        # Raised to 0 or more first: a remainder's sign is not relied on.
        raised = [*_number(-(low // size) * size, literal), _Operation(_ADD)]
        residue = [*(raised if low else []), *_number(size, literal)]
        residues = "".join(outputs[(value - low) % size] for value in range(size))
        for test in _tests(residues, 0, literal):
            yield [
                *reads,
                *residue,
                _Operation(_MODULO),
                *test,
                _Operation(_OUT_NUMBER),
            ]


def _linear_candidates(
    table: str, essential: list[int], inputs: int, literal: int | None
) -> list[list[_Operation]]:
    """Return the literal products and counts that apply."""
    direct = [
        found
        for summed in (False, True)
        if (found := _literal_product(table, essential, inputs, summed=summed))
    ]
    return [*direct, *_counts(table, essential, inputs, literal)]


def _families(
    truth_table: str, inputs: int, *, literal: int | None = None
) -> list[list[list[_Operation]]]:
    """Return a constant's commands, or the products and counts, then the lookups.

    Every input is read, but only the essential ones index the table: an
    ignored input is popped, and the stored table is projected onto the rest.
    """
    if len(set(truth_table)) == 1:
        operations = [_Operation(_IN_NUMBER), _Operation(_POP)] * (inputs - 1)
        operations.append(_Operation(_IN_NUMBER))
        # Subtract the last bit from itself for zero; one needs only a push.
        operations.extend(
            [_Operation(_DUPLICATE), _Operation(_SUBTRACT)]
            if truth_table[0] == "0"
            else [_push(1)]
        )
        operations.append(_Operation(_OUT_NUMBER))
        return [[operations]]
    essential = essential_inputs(truth_table, inputs)
    table = read_at(truth_table, essential, inputs)
    linear = _linear_candidates(table, essential, inputs, literal)
    lookups = [
        _lookup(table, essential, inputs, flipped=flipped, literal=literal)
        for flipped in (False, True)
        if len(essential) > 1
    ]
    return [family for family in (linear, lookups) if family]


def _splits(
    truth_table: str, inputs: int, *, literal: int | None = None
) -> Iterator[list[_Operation]]:
    """Yield programs in one where the leading inputs leave two tables.

    Each prints which one; that bit is the next one's first read.  The next
    one's pushes go down before the program so far if that leaves its answer
    alone on the stack.  Else they go on top of the answer, and ``roll`` by -1
    over one value more brings it up.
    """

    def programs(table: str) -> Iterator[list[_Operation]]:
        later = len(table).bit_length() - 1
        return chain.from_iterable(_families(table, later, literal=literal))

    for bits, *others in split_chains(truth_table, inputs):
        # Whether nothing lies under the answer, and the program.
        found = [(option[0].change == _IN_NUMBER, option) for option in programs(bits)]
        for table in others:
            lead = min((option[:-1] for _, option in found), key=_price)
            clean = [option[:-1] for alone, option in found if alone]
            alone = min(clean, key=_price, default=None)
            found = []
            for option in programs(table):
                at = option.index(_Operation(_IN_NUMBER))
                before, after = option[:at], option[at + 1 :]
                if alone is not None:
                    found.append((not at, [*before, *alone, *after]))
                if before:
                    depth = 1 + sum(_NET[operation.change] for operation in before)
                    minus = (_push(1), _push(2), _Operation(_SUBTRACT))
                    before += [*_number(depth, literal), *minus, _Operation(_ROLL)]
                found.append((False, [*lead, *before, *after]))
        yield from (option for _, option in found)


def _operations(truth_table: str, inputs: int) -> list[_Operation]:
    """Return the narrowest strip of commands for the table."""
    families = chain.from_iterable(_families(truth_table, inputs))
    return min(chain(families, _splits(truth_table, inputs)), key=_price)


def _reads(cells: range, essential: list[int]) -> list[_Operation]:
    """Read ``cells`` into a row number, MSB first, popping the ignored ones."""
    operations: list[_Operation] = []
    started = False
    for cell in cells:
        if cell not in essential:
            operations += [_Operation(_IN_NUMBER), _Operation(_POP)]
            continue
        if started:
            operations += [_push(2), _Operation(_MULTIPLY)]
        operations.append(_Operation(_IN_NUMBER))
        if started:
            operations.append(_Operation(_ADD))
        started = True
    return operations


#: A pair of rows is pushed as e in 1..4; row q of the pair is e // (q + 1) % 2.
_PAIRS = {"10": 1, "01": 2, "11": 3, "00": 4}
_FLIPPED = {"01": 1, "10": 2, "00": 3, "11": 4}


def _lookup(
    table: str,
    essential: list[int],
    inputs: int,
    *,
    flipped: bool = False,
    literal: int | None = None,
) -> list[_Operation]:
    """Push the pairs last first, roll one up by row number, then read its bit.

    ``roll(count, row)`` sinks ``row`` pairs, so pair ``row`` ends on top and
    the number needs neither a sign nor an offset.  The last essential input
    is read only then, so no copy of the row number is kept.  ``flipped``
    stores the complement and negates the answer.
    """
    codes = _FLIPPED if flipped else _PAIRS
    pairs = [codes[table[i : i + 2]] for i in range(0, len(table), 2)]
    last = essential[-1]
    operations = [_push(pair) for pair in reversed(pairs)]
    operations += _number(len(pairs), literal)
    operations += _reads(range(last), essential)
    operations += [
        _Operation(_ROLL),
        _Operation(_IN_NUMBER),
        _push(1),
        _Operation(_ADD),
        _Operation(_DIVIDE),
        _push(2),
        _Operation(_MODULO),
    ]
    if flipped:
        operations.append(_Operation(_NOT))
    operations += _reads(range(last + 1, inputs), essential)
    return [*operations, _Operation(_OUT_NUMBER)]


def _next_colour(colour: Pixel, change: Change) -> Pixel:
    hue, lightness = COLOURS[colour]
    wanted = (hue + change[0]) % 6, (lightness + change[1]) % 3
    return next(
        pixel for pixel, coordinates in COLOURS.items() if coordinates == wanted
    )


def _columns(operations: Sequence[_Operation]) -> int:
    """Columns :func:`strip` gives the commands' blocks, the halt's aside."""
    columns, spare = 0, False
    for operation in operations:
        size = operation.size - (spare and operation.size > 2)
        columns += (size + 1) // 2
        spare = size % 2 == 1
    return columns


def _price(operations: Sequence[_Operation]) -> tuple[int, int]:
    """Rank commands by strip width, then by count."""
    return _columns(operations), len(operations)


def strip(operations: Sequence[_Operation], initial: Pixel = _INITIAL) -> Raster:
    """Lay the commands out as two rows of blocks, left to right.

    Each block fills columns downward, so the top of its right column is its
    exit and touches the next block.  An odd block leaves the cell below that
    exit spare; a push of three or more takes it, two cells joining it to the
    rest.  The halt is an L over the last command's spare cell: both ends of
    its left column and of every other side face black or the edge, so no exit
    remains.
    """
    rows: list[list[Pixel]] = [[], []]
    colour, spare = initial, False
    for operation in operations:
        size = operation.size
        if spare and size > 2:
            rows[1][-1] = colour
            size -= 1
        rows[0] += [colour] * ((size + 1) // 2)
        rows[1] += [colour] * (size // 2)
        spare = size % 2 == 1
        if spare:
            rows[1].append(BLACK)
        colour = _next_colour(colour, operation.change)
    assert rows[1][-2:] == [BLACK, BLACK], "the halt needs two single-codel commands"
    rows[1][-1] = colour
    for row in rows:
        row.append(colour)
    return Raster(tuple(map(tuple, rows)))
