"""Collatz walks that end on line 2 and never return to a line.

A walk is its lines in running order, each with whether it holds a command:
a command line moves the pointer on by the Collatz step, and any other holds
``jump if 1``, which moves it up one line.
"""

from __future__ import annotations

from math import ceil, gcd, log2

type Walk = list[tuple[int, bool]]

#: Lines under the threshold a command, where :func:`_steered` is tried: the
#: least width that finishes varies with the length, 2 to 2.3 from 60 commands.
_WIDTHS = (1, 1.2, 1.4, 1.6, 1.8, 2, 2.3, 2.6, 3)


def _step(line: int) -> int:
    return 3 * line + 1 if line % 2 else line // 2


def _steered(commands: int, threshold: int) -> Walk | None:
    """Step from odd lines under ``threshold`` and even ones over it.

    Any other line jumps, which mends its parity, and so does one whose step
    is taken or leads only to taken lines within two more.  With ``commands``
    nearly placed it halves down to line 2.  None where it is walled in: each
    line is settled as it is met.
    """
    used: set[int] = set()

    def free(line: int, depth: int) -> bool:
        if line in used:
            return False
        return (
            depth == 0
            or line == 2
            or free(_step(line), depth - 1)
            or free(line + 1, depth - 1)
        )

    walk: Walk = []
    line, left = threshold, commands
    while line != 2:
        used.add(line)
        halving = line >= threshold or left < line.bit_length()
        steps = halving != line % 2
        if not free(_step(line) if steps else line + 1, 2):
            steps = not steps
            if not free(_step(line) if steps else line + 1, 2):
                return None
        walk.append((line, steps))
        left -= steps
        line = _step(line) if steps else line + 1
        if left < -commands:
            return None
    return [*walk, (2, True)] if left <= 1 else None


def _slotted(commands: int) -> Walk:
    """Visit slots of [X, 2X) in an order that repeats none; docs/proofs."""
    # From 1,695 lines on some q within a few percent of the first has a p.
    base = 4 * commands + 1695
    lead, spare = 3.5, 0.5
    q = int(base / 8.4)
    while True:
        p = ceil(q * log2(1.5 * (1 + lead / base)))
        if p <= q * log2(1.5 * (1 + (lead + spare) / base)) and gcd(p, q) == 1:
            break
        q -= 1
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
    while line != 2:
        walk.append((line, line % 2 == 0))
        line = line + 1 if line % 2 else line // 2
    return [*walk, (2, True)]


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


def shortest_walk(commands: int) -> Walk:
    """Return the walk of ``commands`` commands that adds fewest characters."""
    steered = (_steered(commands, max(5, int(w * commands))) for w in _WIDTHS)
    walks = [_slotted(commands), *(walk for walk in steered if walk)]
    return min((_last(walk, commands) for walk in walks), key=_size)
