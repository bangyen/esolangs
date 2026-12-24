"""Piet state-machine walk: a ring of moves on the stack, its rotation the state.

The ring holds two cells a state, the one for a 0 first, and the state's pair
is on top.  A step rolls the ring by the input, copies the top cell and rolls
by that: a cell is the turn from itself to the next state's pair.  Whole laps
change nothing, so a state whose answer is the marked one has a lap more in its
first cell, and one comparison reads the answer.

The steps are drawn one after another, or once: a loop keeps the inputs left
under the ring.  Its body is a row of blocks, and ``pointer`` turns down off
its end while inputs are left.  The white row below then leads back: a slide
turns clockwise at every wall, so it goes left, up the white column before the
body, and right into it.

Size:
    Two rows.  The loop's body is 20 codels and four pushes of at most the
    ring's length plus one, whatever the inputs; the ring costs its cells once.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from functools import cache

from esolangs.generation.machine import STATES, Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.piet.generator.operations import (
    _DUPLICATE,
    _GREATER,
    _IN_NUMBER,
    _INITIAL,
    _NOT,
    _OUT_NUMBER,
    _POINTER,
    _POP,
    _ROLL,
    _SUBTRACT,
    _columns,
    _next_colour,
    _number,
    _Operation,
    _push,
    strip,
)
from esolangs.raster import Raster
from esolangs.runtime.codels import WHITE

_READ, _DROP = _Operation(_IN_NUMBER), _Operation(_POP)
_TURN = _Operation(_ROLL)
#: ``a b -> b a``.
_SWAP = (_push(2), _push(1), _TURN)


def _codels(operations: Sequence[_Operation]) -> int:
    return sum(operation.size for operation in operations)


@cache
def _row_number(value: int) -> tuple[_Operation, ...]:
    """Push ``value`` in the fewest codels: a row has no second one to use."""
    return min((_number(value, most) for most in (None, 4, 5, 6)), key=_codels)


def _step(cells: tuple[_Operation, ...]) -> list[_Operation]:
    """Roll the ring, whose length ``cells`` pushes, by an input and the move."""
    return [*cells, _READ, _TURN, _Operation(_DUPLICATE), *cells, *_SWAP, _TURN]


def _ring(found: Machine, *, marked: bool) -> list[_Operation]:
    """Push the ring, the start's pair on top."""
    states = len(found.answers)
    length = 2 * states
    cells: list[_Operation] = []
    for at in reversed(range(length)):
        state, bit = (found.start + at // 2) % states, at % 2
        to = found.moves[bit][state]
        # A move no row makes is the cheapest cell.
        turn = 1 if to is None else (2 * (to - state) - bit) % length
        if not bit and found.answers[state] is marked:
            turn += length
        cells += _number(turn)
    return cells


def _looped(
    before: Sequence[_Operation],
    body: Sequence[_Operation],
    after: Sequence[_Operation],
) -> Raster:
    """Draw ``body``, which ends on ``pointer``, as a loop between two strips."""
    # The last command of ``before`` runs on entering the block of a command
    # that never does: a strip's last two columns are left out.
    lead = strip([*before, _DROP, _DROP]).rows
    top, bottom = ([*row[:-2], WHITE] for row in lead)
    colour = _INITIAL
    for operation in body:
        top += [colour] * operation.size
        colour = _next_colour(colour, operation.change)
    bottom += [WHITE] * _codels(body)
    # The turn's own block pops the count.  Two codels, so that no push takes
    # the lower one, which is then the way down.
    tail = strip([_Operation(_POP, 2), *after], colour).rows
    top += tail[0]
    bottom += [WHITE, *tail[1][1:]]
    return Raster((tuple(top), tuple(bottom)))


def _body(length: int) -> list[_Operation]:
    """Return one lap: sink the count, step, lift it, take one off and test it."""
    below = _row_number(length + 1)
    one, take, copy = _push(1), _Operation(_SUBTRACT), _Operation(_DUPLICATE)
    return [
        *(*below, one, _TURN),
        *_step(_row_number(length)),
        *(*below, copy, one, take, _TURN),
        *(one, take, copy, _Operation(_NOT), _Operation(_NOT), _Operation(_POINTER)),
    ]


def _parts(
    found: Machine, before: int, after: int
) -> Iterator[tuple[list[_Operation], list[_Operation]]]:
    """Yield what comes ahead of the steps and after them, by numbering and mark."""
    for numbered in numberings(found):
        for marked in (True, False):
            yield (
                [_READ, _DROP] * before + _ring(numbered, marked=marked),
                [
                    *_number(2 * len(found.answers) - 1),
                    _Operation(_GREATER),
                    *([] if marked else [_Operation(_NOT)]),
                    *[_READ, _DROP] * after,
                    _Operation(_OUT_NUMBER),
                ],
            )


def walked(table: str, n: int, beat: int) -> Raster | None:
    """Return the smallest walk under ``beat`` codels, or None."""
    used = essential_inputs(table, n)
    if not used:
        return None
    # Ignored inputs at either end are dropped; inside, walked.
    span = list(range(used[0], used[-1] + 1))
    # A state costs 18 codels at six states and 33 at twenty, and the steps more.
    limit = min(STATES, beat // 16)
    found = machine(read_at(table, span, n), limit) if limit else None
    if found is None:
        return None
    length, reads = 2 * len(found.answers), len(span)
    steps, body = _step(_number(length)) * reads, _body(length)
    parts = list(_parts(found, used[0], n - 1 - used[-1]))
    straight = min(([*lead, *steps, *tail] for lead, tail in parts), key=_columns)
    lead, tail = min(parts, key=lambda part: sum(map(_columns, part)))
    if 2 * (_columns(lead) + _codels(body)) < beat:
        looped = _looped([*lead, *_number(reads)], body, tail)
        if 2 * len(looped.rows[0]) < min(beat, 2 * (_columns(straight) + 1)):
            return looped
    return strip(straight) if 2 * (_columns(straight) + 1) < beat else None
