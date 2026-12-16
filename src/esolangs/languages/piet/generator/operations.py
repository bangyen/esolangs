"""Build linear-size raster lookups for Boolean truth tables.

A constant half is not folded ([ablations.halved_lookup]); a repeated
subtable is not shared: a strip has no jump, and copying an entry back costs a
depth-sized push (one codel per level), more than the 1.5-codel entry it
replaces.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from esolangs.generation.lookup import exceptional_row, majority_bias
from esolangs.generation.projection import essential_inputs, read_at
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


def _majority_count(
    table: str, essential: list[int], inputs: int
) -> list[_Operation] | None:
    """Count essential bits for majority or its complement, draining other reads."""
    invert = majority_bias(table, len(essential))
    if invert is None:
        return None
    operations = []
    seeded = False
    for cell in range(inputs):
        operations.append(_Operation(_IN_NUMBER))
        if cell not in essential:
            operations.append(_Operation(_POP))
        elif seeded:
            operations.append(_Operation(_ADD))
        else:
            seeded = True
    for _ in range(len(essential) // 2):
        operations.extend((_push(1), _Operation(_SUBTRACT)))
    operations.extend((_push(1), _Operation(_NOT), _Operation(_GREATER)))
    if invert:
        operations.append(_Operation(_NOT))
    operations.append(_Operation(_OUT_NUMBER))
    return operations


def _linear_candidates(
    table: str, essential: list[int], inputs: int
) -> list[list[_Operation]]:
    """Prefer literal products over a majority count, when either applies."""
    direct = [
        found
        for summed in (False, True)
        if (found := _literal_product(table, essential, inputs, summed=summed))
    ]
    if direct:
        return direct
    majority = _majority_count(table, essential, inputs)
    return [] if majority is None else [majority]


def _candidates(
    truth_table: str,
    inputs: int,
    *,
    projection: tuple[list[int], str] | None = None,
    linear: list[list[_Operation]] | None = None,
) -> list[list[_Operation]]:
    """Return literal products, a majority count, or the plain lookup.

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
        return [operations]
    if projection is None:
        essential = essential_inputs(truth_table, inputs)
        truth_table = read_at(truth_table, essential, inputs)
    else:
        essential, truth_table = projection
    if linear is None:
        linear = _linear_candidates(truth_table, essential, inputs)
    if linear:
        return linear
    # An entry is 1 codel for a 1 and 2 for a 0: the complemented table is
    # also stored, with a ``not`` on the selected entry.
    complement = "".join("10"[int(bit)] for bit in truth_table)
    return [
        _lookup(truth_table, essential, inputs),
        _lookup(complement, essential, inputs, flipped=True),
    ]


def _operations(
    truth_table: str, inputs: int, *, candidates: list[list[_Operation]] | None = None
) -> list[_Operation]:
    """Return the shortest strip of commands for the table."""
    if candidates is None:
        candidates = _candidates(truth_table, inputs)
    return min(candidates, key=_area)


def _area(operations: list[_Operation]) -> int:
    return sum(operation.size for operation in operations)


def _row_number(essential: list[int], inputs: int, start: int) -> list[_Operation]:
    """Read inputs ``start`` on into a row number, MSB first, popping ignored ones."""
    operations = [_push(1), _Operation(_NOT)]
    for i in range(start, inputs):
        if i in essential:
            operations.extend(
                (
                    _push(2),
                    _Operation(_MULTIPLY),
                    _Operation(_IN_NUMBER),
                    _Operation(_ADD),
                )
            )
        else:
            operations.extend((_Operation(_IN_NUMBER), _Operation(_POP)))
    return operations


def _select(size: int) -> list[_Operation]:
    """Roll the entry at the row number to the top of ``size`` stacked entries.

    roll expects [..., depth, rolls].  Swap the table past the row number, then
    -(row + 1) rotates the requested entry to the top.
    """
    return [
        _push(size),
        _push(2),
        _push(1),
        _Operation(_ROLL),
        _push(1),
        _Operation(_ADD),
        _push(1),
        _push(2),
        _Operation(_SUBTRACT),
        _Operation(_MULTIPLY),
        _Operation(_ROLL),
    ]


def _entries(table: str) -> list[_Operation]:
    operations: list[_Operation] = []
    for bit in table:
        operations.append(_push(1))
        if bit == "0":
            operations.append(_Operation(_NOT))
    return operations


def _lookup(
    table: str, essential: list[int], inputs: int, *, flipped: bool = False
) -> list[_Operation]:
    """Return the table pushed whole and the row number rolled to the top.

    ``flipped`` marks a complemented ``table``: the selected entry is negated.
    """
    return [
        *_entries(table),
        *_row_number(essential, inputs, 0),
        *_select(len(table)),
        *([_Operation(_NOT)] if flipped else []),
        _Operation(_OUT_NUMBER),
    ]


def _next_colour(colour: Pixel, change: Change) -> Pixel:
    hue, lightness = COLOURS[colour]
    wanted = (hue + change[0]) % 6, (lightness + change[1]) % 3
    return next(
        pixel for pixel, coordinates in COLOURS.items() if coordinates == wanted
    )


def strip(
    operations: list[_Operation],
    initial: Pixel,
    next_colour: Callable[[Pixel, Change], Pixel],
) -> Raster:
    """Lay ``operations`` out as one row of blocks, block traversal rules.

    A three-codel initial block reaches row 1.  It supplies the first read
    or an ignored pop; the final vertical block is entered at its middle codel,
    so every DP/CC exit is blocked and the program terminates.
    """
    blocks: list[tuple[Pixel, int]] = []
    first_read = operations[0].change == _IN_NUMBER
    colour = next_colour(initial, _IN_NUMBER if first_read else _POP)
    if first_read:
        operations = operations[1:]
    for operation in operations:
        blocks.append((colour, operation.size))
        colour = next_colour(colour, operation.change)

    width = 2 + sum(size for _, size in blocks) + 1
    rows = [[BLACK for _ in range(width)] for _ in range(3)]
    rows[0][0] = rows[1][0] = rows[1][1] = initial
    x = 2
    for block_colour, size in blocks:
        rows[1][x : x + size] = [block_colour] * size
        x += size
    rows[0][x] = rows[1][x] = rows[2][x] = colour
    return Raster(tuple(tuple(row) for row in rows))


def compact_strip(
    operations: list[_Operation],
    initial: Pixel,
    next_colour: Callable[[Pixel, Change], Pixel],
) -> Raster:
    """Lay ``operations`` out in 2-codel-tall columns along rows 1 and 2.

    Only the chunk route uses it, which pushes its entries before any read,
    so the initial block is always an ignored pop.
    """
    assert operations[0].change != _IN_NUMBER
    blocks: list[tuple[Pixel, int]] = []
    colour = next_colour(initial, _POP)
    for operation in operations:
        blocks.append((colour, operation.size))
        colour = next_colour(colour, operation.change)

    width = 2 + sum((size + 1) // 2 for _, size in blocks) + 1
    rows = [[BLACK for _ in range(width)] for _ in range(3)]
    rows[0][0] = rows[1][0] = rows[1][1] = initial
    x = 2
    for block_colour, size in blocks:
        for k in range(size):
            rows[1 + (k & 1)][x + (k >> 1)] = block_colour
        x += (size + 1) // 2
    rows[0][x] = rows[1][x] = rows[2][x] = colour
    return Raster(tuple(tuple(row) for row in rows))
