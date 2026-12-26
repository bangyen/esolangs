"""Collatz walks that end on line 2 and never return to a line.

A walk is its lines in running order, each with whether it holds a command:
a command line moves the pointer on by the Collatz step, and any other holds
``jump if 1``, which moves it up one line.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import islice
from math import ceil, log2

type Walk = list[tuple[int, bool]]

#: Lines a steered walk looks ahead.  Twelve save 2% more.
_AHEAD = 8


def _step(line: int) -> int:
    return 3 * line + 1 if line % 2 else line // 2


def _halved(line: int) -> Walk:
    """Return the walk down to line 2 that halves the even lines."""
    walk = [(line, line % 2 == 0)]
    while line != 2:
        line = line + 1 if line % 2 else line // 2
        walk.append((line, line % 2 == 0))
    return walk


def _steered(
    line: int, commands: int, low: int, high: int, used: set[int]
) -> Iterator[tuple[int, bool]]:
    """Walk from ``line`` within ``low`` to ``high``, the way that jumps least.

    It is the least over the next :data:`_AHEAD` lines, none in ``used``.  Where
    none are left the walk makes for the middle.  It halves down to line 2 as soon
    as that places the last of ``commands`` and meets no line in ``used``.  Each
    line is settled as it is met, so it may be walled in, and then ends short of 2.
    """

    def free(line: int, depth: int) -> bool:
        return line not in used and (
            depth == 0
            or line == 2
            or free(_step(line), depth - 1)
            or free(line + 1, depth - 1)
        )

    def most(line: int, depth: int) -> int:
        """Return the most commands on the next lines, under 0 if they end."""
        if line in used or not low <= line <= high:
            return -_AHEAD - 2
        if depth == 0:
            return 0
        used.add(line)
        placed = 1 + most(_step(line), depth - 1)
        # A jump leaves one line fewer for commands.
        if placed < depth - 1:
            placed = max(placed, most(line + 1, depth - 1))
        used.remove(line)
        return placed

    while True:
        down = _halved(line)
        if commands <= sum(steps for _, steps in down) and used.isdisjoint(
            line for line, _ in down
        ):
            yield from down
            return
        used.add(line)
        stepped, jumped = 1 + most(_step(line), _AHEAD), most(line + 1, _AHEAD)
        steps = stepped >= jumped
        if max(stepped, jumped) < 0:
            steps = (line % 2 == 0) == (line >= 2 * high // 5)
        if not free(_step(line) if steps else line + 1, 3):
            steps = not steps
            if not free(_step(line) if steps else line + 1, 3):
                return
        yield line, steps
        commands -= steps
        line = _step(line) if steps else line + 1


def _coprime(low: float, high: float, most: int) -> tuple[int, int]:
    """Return a coprime p and q, q at most ``most``, with p/q in ``low`` to ``high``.

    The first fraction between them on the Stern-Brocot tree, added to one it lies
    between as often as fits, gives fractions in lowest terms that near it.
    """
    under, over = (0, 1), (1, 1)
    while True:
        p, q = under[0] + over[0], under[1] + over[1]
        if p < low * q:
            under = p, q
        elif p > high * q:
            over = p, q
        else:
            break
    found = [(p, q)]
    for start, step in (under, over):
        times = (most - step) // q
        near = start + times * p, step + times * q
        if low * near[1] <= near[0] <= high * near[1]:
            found.append(near)
    return max(found, key=lambda pair: pair[1])


def _slotted(commands: int) -> Walk:
    """Visit slots of [X, 2X) in an order that repeats none; docs/proofs."""
    # Four lines a command leave slots to spare: 2% at 2,632 commands, the least of
    # those tried up to five million.
    base = 4 * commands + 1695
    lead, spare = 3.5, 0.5
    low, high = (log2(1.5 * (1 + over / base)) for over in (lead, lead + spare))
    p, q = _coprime(low, high, int(base / 8.4))
    walk: Walk = []
    # The last slots of the cycle, as many as hold the commands.
    slot = -min(q - 1, commands // 2 + 1) * p % q
    line = ceil(base * 2 ** (slot / q))
    while slot:
        stand = 2 ** (slot / q) * (base + lead + spare - 0.25)
        while line < stand:
            walk.append((line, False))
            line += 1
        if slot + p >= q:
            if line % 2:
                walk.append((line, False))
                line += 1
            walk.append((line, True))
            line //= 2
        if line % 2 == 0:
            walk.append((line, False))
            line += 1
        walk += [(line, True), (3 * line + 1, True)]
        line = (3 * line + 1) // 2
        slot = (slot + p) % q
    return walk + _halved(line)


def _last(walk: Walk, commands: int) -> Walk:
    """Return the end of ``walk`` that holds just ``commands`` commands."""
    at = len(walk)
    while commands:
        at -= 1
        commands -= walk[at][1]
    return walk[at:]


def _size(walk: Walk) -> int:
    """Return the characters a walk adds to its commands: newlines and jumps."""
    return max(line for line, _ in walk) + 9 * sum(not held for _, held in walk)


def looped_walk(before: int, after: int) -> tuple[Walk, tuple[int, int, int]] | None:
    """Return a walk with a loop in a loop, and its spare commands.

    ``before`` commands lead to the outer loop, which holds five commands, the inner
    loop of seven and its test, then two and its own test; ``after`` follow.
    ``jump if`` moves up onto a loop's first line, and the Collatz step goes on.
    Commands to spare come after the five, the seven and the two.
    """
    # Steered from line 379 between 16 and 384, a walk comes back under its lines
    # at 48 and 56 on those at 73 and 68.  Of the starts and bands with two such loops
    # that hold the commands, it leaves the shortest programs that were never longer
    # than a search's by over 5%.
    opening = list(islice(_steered(379, 100, 16, 384, set()), 74))
    lead = opening[:48]
    while sum(steps for _, steps in lead) < before:
        lead.insert(0, (2 * lead[0][0], True))
    walk = [*_last(lead, before), *opening[48:]]
    room, used = after + 45, {line for line, _ in walk}
    walk += _steered(_step(walk[-1][0]), after + 1, 2 * room // 5, 6 * room, used)
    return (walk, (3, 1, 2)) if walk[-1][0] == 2 else None


def shortest_walk(commands: int) -> Walk:
    """Return the walk of ``commands`` commands that adds fewest characters."""
    high = 7 * commands + 10
    steered = [*_steered(high // 2, commands, commands // 2, high, set())]
    walks = [_slotted(commands), steered]
    return min(
        (_last(walk, commands) for walk in walks if walk and walk[-1][0] == 2),
        key=_size,
    )
