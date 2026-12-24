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
    ones, n=12: 68 codels.  :mod:`.walk` counts the inputs instead, for the tables
    that ignore the last ones.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from itertools import chain, combinations_with_replacement, pairwise, product

from esolangs.generation.machine import STATES, Machine, machine, numberings, pairs
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.languages.piet.generator.operations import (
    _ADD,
    _DUPLICATE,
    _GREATER,
    _IN_NUMBER,
    _INITIAL,
    _NOT,
    _OUT_NUMBER,
    _POINTER,
    _POP,
    _PUSH,
    _ROLL,
    Pixel,
    _columns,
    _next_colour,
    _number,
    _Operation,
    _price,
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

#: Bring the held input up, add it to three copies of the one read, and turn.
_FETCHED = (_Operation(_ROLL), *(_Operation(_ADD),) * 3, _Operation(_ROLL))

#: A codel's colour and its block.
type _Cell = tuple[Pixel, int]

_BLACK: _Cell = BLACK, -1


def paired(table: str, n: int, beat: int) -> Raster | None:
    """Return the narrowest ring that reads the halves in step, or None.

    The first half waits under the wheel, its first input on top.  A lap reads one
    of the second's, brings the held one up and turns by it once and by the other
    three times, past the answer, which stays the third of a state's five entries.
    """
    if n % 2:
        return None
    _, order, *_ = named_orders(range(n))
    found = machine(read_at(table, order, n), min(STATES, beat // 6))
    if found is None:
        return None
    states = pairs(found)
    k = len(states.answers)
    size = 5 * k
    held = [_Operation(_IN_NUMBER)]
    for at in range(2, n // 2 + 1):
        # Sink the input under those before it.
        held += [_Operation(_IN_NUMBER), *_number(at), _push(1), _Operation(_ROLL)]
    wheels = set()
    for places in ([*range(k)], [*range(k)][::-1]):
        entries = []
        for place in range(k):
            state = places.index((places[0] + place) % k)
            turns = [
                (5 * (places[states.moves[first][second][state]] - places[state]) - at)
                % size
                for at, first, second in ((0, 0, 0), (1, 1, 0), (3, 0, 1), (4, 1, 1))
            ]
            entries += [*turns[:2], int(bool(states.answers[state])), *turns[2:]]
        wheels.add((*held, *_pushed(entries)))
    best = None
    for pushes in sorted(wheels, key=lambda pushes: (_columns(pushes), str(pushes))):
        if 2 * _columns(pushes) >= beat:
            break
        image = _draw(pushes, size, held=True)
        if image is not None and 2 * len(image.rows[0]) < beat:
            best, beat = image, 2 * len(image.rows[0])
    return best


def ringed(table: str, n: int, beat: int) -> Raster | None:
    """Return the narrowest ring over the orders tried, None from ``beat`` codels.

    None as well where every ring tried puts two blocks of a colour together.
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
    wheels = {(*ahead, *_wheel(*drawn)) for drawn in _orders(found)}
    size = 3 * len(found.answers)
    best = None
    for pushes in sorted(wheels, key=lambda pushes: (_columns(pushes), str(pushes))):
        if 2 * _columns(pushes) >= beat:
            break
        image = _draw(pushes, size)
        if image is not None and 2 * len(image.rows[0]) < beat:
            best, beat = image, 2 * len(image.rows[0])
    return best


def _orders(found: Machine) -> Iterator[tuple[Machine, list[int]]]:
    """Yield the states around the wheel: by age, by use, chained, and as numbered.

    A chain goes on to the oldest left that the last one moves to, or of all.
    """
    uses = Counter(to for half in found.moves for to in half)
    ages = [*range(len(found.answers))]
    left = [state for state in ages if state != found.start]
    tail = [found.start]
    while left:
        ahead = {half[tail[-1]] for half in found.moves}
        tail.append(next((state for state in left if state in ahead), left[0]))
        left.remove(tail[-1])
    for order in (ages, sorted(ages, key=lambda state: uses[state]), tail):
        yield found, order
        yield found, order[::-1]
    for drawn in numberings(found):
        yield drawn, ages
        yield drawn, ages[::-1]


def _wheel(found: Machine, order: list[int]) -> list[_Operation]:
    """Return the pushes of the wheel, the start state's entries last."""
    size = 3 * len(order)
    at = {state: 3 * place for place, state in enumerate(order)}
    turn = at[found.start]
    entries = []
    for state in order[turn // 3 :] + order[: turn // 3]:
        # A move no row makes goes where the state's other one does.
        made = [to for half in found.moves if (to := half[state]) is not None]
        for bit, to in enumerate((made[0], made[-1]) if made else (state, state)):
            entries.append((at[to] - at[state] - bit) % size)
        entries.append(int(bool(found.answers[state])))
    return _pushed(entries)


def _pushed(entries: Sequence[int]) -> list[_Operation]:
    """Return the pushes that leave ``entries``, the first on top."""
    pushes: list[_Operation] = []
    last = None
    for entry in reversed(entries):
        choices = [_number(entry)]
        if entry == last:
            choices.append((_Operation(_DUPLICATE),))
        pushes += min(choices, key=_price)
        last = entry
    return pushes


def _draw(
    pushes: Sequence[_Operation], size: int, *, held: bool = False
) -> Raster | None:
    """Return the pushes and the ring, widened until no two blocks merge.

    With ``held``, the lower lane first brings an input up from under the wheel,
    its size and three copies of the input read.
    """
    fetch: list[_Operation] = []
    if held:
        fetch = [
            _Operation(_DUPLICATE),
            *_row(size + 5),
            *_row(size + 4),
            *_FETCHED,
        ]
    strip, colour = _strip(pushes)
    start = max(len(strip[0]) - 1, 0)
    pairs = sorted(
        product(_counts(size), repeat=2), key=lambda pair: _codels(pair[0] + pair[1])
    )
    best: Raster | None = None
    for turn, back in pairs:
        upper = [*turn, *_TEST]
        lower = [*fetch, _Operation(_DUPLICATE), *back, *_SWAP, _Operation(_ROLL)]
        # The upper lane is as long as the lower: one block takes the rest.
        need = max(0, _codels(lower) - _codels(upper) - 1)
        #: Only a push counts its block's codels.
        wide = [at for at, command in enumerate(upper) if command.change != _PUSH]
        for spare in range(need, need + _SPARE + 1):
            # The exit is four columns past the pointer's.
            width = len(strip[0]) + _codels(upper) + spare + 5
            if best is not None and width >= len(best.rows[0]):
                break
            options = combinations_with_replacement(wide, spare - need)
            for widened, rest in product(options, wide if need else wide[:1]):
                blocks = Counter(widened)
                blocks[rest] += need
                ring = _ring(upper, lower, colour, blocks, held=held)
                if ring is None:
                    continue
                rows = [strip[row] + ring[row] for row in (0, 1)]
                if not _merges(rows, start):
                    best = Raster(tuple(tuple(cell[0] for cell in row) for row in rows))
                    break
    return best


def _codels(commands: Sequence[_Operation]) -> int:
    return sum(command.size for command in commands)


def _row(value: int) -> tuple[_Operation, ...]:
    """Push ``value`` in the fewest codels."""
    return min(_counts(value), key=_codels)


def _counts(value: int) -> list[tuple[_Operation, ...]]:
    """Return the ways to push ``value`` along one row."""
    return list(dict.fromkeys(_number(value, most) for most in (4, 5, 6, 8, None)))


def _strip(pushes: Sequence[_Operation]) -> tuple[list[list[_Cell]], Pixel]:
    """Return the pushes as two rows ending over black, and the next colour."""
    rows: list[list[_Cell]] = [[], []]
    colour, spare = _INITIAL, False
    for block, command in enumerate(pushes):
        size, last = command.size, block == len(pushes) - 1
        # The last block keeps an odd count, whose exit stands over black.
        if spare and size > 2 and not (last and size % 2):
            rows[1][-1] = colour, block
            size -= 1
        cell = colour, block
        rows[0] += [cell] * ((size + 1) // 2)
        rows[1] += [cell] * (size // 2)
        spare = size % 2 == 1
        if spare:
            rows[1].append(_BLACK)
        elif last:
            rows[0].append(cell)
            rows[1][-1:] = [_BLACK, _BLACK]
        colour = _next_colour(colour, command.change)
    return rows, colour


def _ring(
    upper: Sequence[_Operation],
    lower: Sequence[_Operation],
    first: Pixel,
    widened: Counter[int],
    *,
    held: bool,
) -> list[list[_Cell]] | None:
    """Return the ring's two rows with the exit, None if the lower lane is longer.

    The turn down runs a command too: the roll, or a copy of a bit that has to wait.
    """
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
    colour = _next_colour(colour, _DUPLICATE if held else _ROLL)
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
