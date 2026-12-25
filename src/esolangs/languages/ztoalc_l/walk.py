"""Collatz walks that end on line 2 and never return to a line.

A walk is its lines in running order, each with whether it holds a command:
a command line moves the pointer on by the Collatz step, and any other holds
``jump if 1``, which moves it up one line.
"""

from __future__ import annotations

from math import ceil, gcd, log2

type Walk = list[tuple[int, bool]]

#: Lines under a steered walk's threshold a command.  From 1.8 to 2.4 the walk
#: nearly always finishes; trying nine widths saved 8.4% on the 12 benchmark tables.
_WIDTH = 2


def _step(line: int) -> int:
    return 3 * line + 1 if line % 2 else line // 2


def _steered(commands: int) -> Walk | None:
    """Step from odd lines under the threshold and even ones over it.

    Any other line jumps, which mends its parity, and so does one whose step
    is taken or leads only to taken lines within two more.  With ``commands``
    nearly placed it halves down to line 2.  None where it is walled in: each
    line is settled as it is met.
    """
    threshold = max(5, _WIDTH * commands)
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


def looped_walk(before: int, body: int, after: int) -> tuple[Walk, int] | None:
    """Return the shortest walk found with a loop in it, and its spare commands.

    ``before`` commands lead to the loop, whose ``body`` commands and any spare
    ones end on a test: ``jump if`` moves up onto the loop's first line, and the
    Collatz step goes on to ``after`` commands.  A steered walk passes such a line
    wherever it steps from just under one it has met, so a longer one is trimmed.
    """
    total = before + body + 1 + after
    found: list[tuple[Walk, int]] = []
    for commands in range(total, 2 * total, total // 80 + 1):
        walk = _steered(commands) or []
        most = sum(steps for _, steps in walk)
        met: dict[int, tuple[int, int]] = {}
        held = 0
        for at, (line, steps) in enumerate(walk):
            first, lead = met.get(line + 1, (0, -1))
            spare = held - lead - body
            if steps and lead >= before and spare >= 0 and most - held > after:
                found.append((_last(walk[:first], before) + walk[first:], spare))
            met[line] = at, held
            held += steps
    return min(found, key=lambda pair: _size(pair[0]), default=None)


def shortest_walk(commands: int) -> Walk:
    """Return the walk of ``commands`` commands that adds fewest characters."""
    walks = [_slotted(commands), *filter(None, [_steered(commands)])]
    return min((_last(walk, commands) for walk in walks), key=_size)
