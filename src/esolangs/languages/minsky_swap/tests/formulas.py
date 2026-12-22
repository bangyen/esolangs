"""Minsky Swap's emitted characters: the commands line, then the jump targets."""

from decimal import Decimal
from math import comb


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
