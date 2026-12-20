"""Minsky Swap's emitted characters: the commands line, then the jump targets."""

from decimal import Decimal
from math import comb

#: Maxima at n = 1..7 of the pair cascade and the diagram, whose proofs
#: language.toml cites.
_PROVED = {1: 25, 2: 38, 3: 57, 4: 92, 5: 163, 6: 263, 7: 436}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """R: the most the shortest of the cascades and the diagram takes.

    With p ``10`` pairs the cascade takes a constant plus p, so it wants many,
    while every other pair a block holds is what tells it from the next: p
    caps each level's distinct nodes, and the diagram's length with them.
    """
    if n < 7:
        return {"R": _PROVED[n]}
    held = min(held_chars(n, 2), held_chars(n, 3))
    if n == 7:
        return {"R": min(_PROVED[n], held)}
    rows = 1 << (n - 1)
    cascade = _full_chars(n, "") - (rows - 1)
    race = max(min(cascade + p, diagram_chars(level_widths(n, p))) for p in range(rows))
    return {"R": min(race, held)}


def held_chars(n: int, held: int) -> int:
    """The longest cascade with ``held`` inputs kept back, all of them essential.

    One ``~`` takes the top place, whose target is 6, so that the ladder and
    its answers are whole; every other target is as wide as place 0's.
    """
    size, rows = 1 << held, 1 << (n - held)
    top = (1 << size) - 1
    answers = top + 2 * size - 1
    bottom = 6 + 3 * top
    body = bottom + 1 + answers
    targets = [body, *[2] * answers]
    at = body - 1
    for i in range(n - held):
        at += 6 + (rows >> (i + 1))
        targets += [at + 1] * 2
    for before in range(held):
        most = 2 * ((1 << before) - 1)
        done = at + 3 * most + 1
        targets += [1 if i % 2 else done - 2 * i for i in range(most)]
        at = done + 1
    at += 1 + rows
    targets += [at + 1, 6, *[bottom] * (rows - 1)]
    return at + sum(len(str(target)) + 1 for target in targets)


def level_widths(n: int, p: int) -> list[int]:
    """Most distinct nonconstant nodes a level, over tables with ``p`` ``10`` pairs.

    A block of P pairs with k of them not ``10`` is one of C(P, k) 3^k; the
    distinct blocks of a level share the table's 2^(n-1) - p such pairs.
    """
    widths: list[int] = []
    for depth in range(n):
        pairs = 1 << (n - depth - 1)
        spare, width = (1 << (n - 1)) - p, 0
        for k in range(pairs + 1):
            kinds = comb(pairs, k) * 3**k
            taken = min(kinds, (1 << depth) - width, spare // k if k else kinds)
            width += taken
            spare -= taken * k
            if taken < kinds:
                break
        # Two constants each of the 16 and 4 last tables.
        width = min(width, {n - 1: 2, n - 2: 14}.get(depth, width))
        widths.append(min(width, 2 * widths[-1]) if widths else width)
    return widths


def diagram_chars(widths: list[int]) -> int:
    """Bound a diagram with ``widths`` nonconstant nodes a level.

    The bound of docs/proofs/minsky-swap-resources.md at n=7, for any n.  It
    grows with every width: a node adds at least 2 + 2w characters, w the
    digits of its level's targets, and returns at most 1 + 2w of the slack
    and the jump it forces.
    """
    n = len(widths)
    top = [4 * ((width - 1) // 2) + (width - 1) % 2 for width in widths]
    # The top sum jumps unless every slot holds a child of its own.
    jumps = [int(d == n - 1 or widths[d + 1] < 2 * widths[d]) for d in range(n)]
    cascades = [value + 2 + jump for value, jump in zip(top, jumps, strict=True)]
    ladders = [*top[1:], 0]
    commands = 6 + 2 * n + sum(cascades) + sum(ladders)
    total = commands + 4 + sum(cascades) + 2 * len(str(commands + 1)) + cascades[-1]
    place = 6
    for d in range(n - 1):
        place += 2 + cascades[d] + ladders[d]
        digits = len(str(place + 1))
        # Unused sums and constant children take one digit.
        single = top[d] + 3 - 2 * widths[d]
        if d == n - 2:
            single += max(0, widths[d] - 4, 2 * widths[d] - 16)
        total += cascades[d] * digits - single * (digits - 1)
    return total


def _target_digits(n: int) -> int:
    """Sum decimal widths of the stage targets before the held low bit."""
    rows = 1 << (n - 1)
    skips = (17 + 6 * (i + 1) + rows - (1 << (n - 2 - i)) for i in range(n - 1))
    return sum(Decimal(skip).adjusted() + 1 for skip in skips)


def _full_chars(n: int, _: str) -> int:
    """Worst all-essential pair cascade, with every pair but one equal to 10."""
    if n == 1:
        return 51
    rows = 1 << (n - 1)
    end = 2 * rows + 6 * n + 13
    # All but one pair can target 13 while every high input stays essential.
    return (
        5 * rows
        + 8 * n
        + 23
        + 7 * (Decimal(end).adjusted() + 1)
        + 2 * _target_digits(n)
    )


def witness(n: int) -> str:
    """The first-input projection attains the ignored-tail execution endpoint."""
    return "0" * (1 << (n - 1)) + "1" * (1 << (n - 1))


def source_witness(n: int) -> str:
    """The first-input negation attains the source maximum through n=5."""
    return "1" * (1 << (n - 1)) + "0" * (1 << (n - 1))


def _diagram_commands(program: str) -> int:
    """A diagram template's command count, or 0 for the other routes."""
    commands = program.split("\n", 1)[0]
    return len(commands) if commands.startswith("~~+*~*$") else 0


def _diagram_run(program: str) -> tuple[int, int]:
    """A diagram's most steps and largest second register, over every input.

    Walks the reachable (line, second register) at each input.  A ``~`` on 0
    jumps, else it decrements; an input's run adds 0 or 2.  The one leaf
    swaps to the first register, always 0, for its last jump.
    """
    commands, targets = program.split("\n", 1)
    jumps = iter(map(int, targets.split()))
    target = {at: next(jumps) for at, ch in enumerate(commands, 1) if ch == "~"}
    worst = most = 0
    # Line 1 jumps the leaves to line 6, whose ``*`` holds the second register.
    paths = {(7, 0): 2}
    while paths:
        reached: dict[tuple[int, int], int] = {}
        for (start, held), taken in paths.items():
            for register in (held, held + 2):
                line, value, steps = start + 2, register, taken + 2
                most = max(most, value)
                holds = True
                while line <= len(commands) and commands[line - 1] != "$":
                    steps += 1
                    ch = commands[line - 1]
                    if ch == "*":
                        holds = not holds
                    elif ch == "+":
                        value += holds
                        most = max(most, value)
                    elif holds and value:
                        value -= 1
                    else:
                        line = target[line]
                        continue
                    line += 1
                if line > len(commands):
                    worst = max(worst, steps)
                else:
                    key = line, value
                    reached[key] = max(reached.get(key, 0), steps)
        paths = reached
    return worst, most


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a diagram's most steps."""
    return {"K": _diagram_run(program)[0] if _diagram_commands(program) else 0}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """W: a diagram's exact peak.

    Every run ends on the command count; the pointer, the first register,
    always 0, and the dump flag take a bit each.
    """
    count = _diagram_commands(program)
    if not count:
        return {"W": 0}
    return {"W": count.bit_length() + _diagram_run(program)[1].bit_length() + 3}
