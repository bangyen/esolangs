"""Hold a state machine's moves in one number, read back by remainders.

State ``s`` is an odd code ``d``, and reading a bit takes it to
``N % (2d + offset + bit)``: a generator with one remainder a step needs no
other table.  ``N`` comes from the Chinese remainder theorem.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from functools import cache
from itertools import count
from math import gcd


@cache
def codes(
    states: int,
    accepting: int,
    offset: int,
    fits: Callable[[int, int, int], object],
) -> tuple[int, ...]:
    """Return the states' codes, increasing, the accepting ones last.

    The odd numbers from the least start on, each whose moduli ``2d + offset``
    and one more share no factor but 2 with an earlier code's.  Odd codes
    agree modulo 2, so every table of moves has its ``N``; it holds codes
    under the least modulus.  ``fits`` takes the last rejecting code and the
    first and last accepting ones, and says whether the answers can be told.
    """
    for start in count(1, 2):
        found: list[int] = []
        moduli: list[int] = []
        for code in range(start, 2 * start + offset, 2):
            pair = (2 * code + offset, 2 * code + offset + 1)
            if all(gcd(one, old) <= 2 for one in pair for old in moduli):
                found.append(code)
                moduli += pair
                if len(found) == states:
                    if fits(found[-accepting - 1], found[-accepting], found[-1]):
                        return tuple(found)
                    break
    raise AssertionError  # pragma: no cover - the starts are unbounded


def residues(pairs: Iterable[tuple[int, int]]) -> int:
    """Return the least number leaving each remainder by its modulus.

    The remainders agree modulo any factor two moduli share.
    """
    number, product = 0, 1
    for modulus, remainder in pairs:
        shared = gcd(product, modulus)
        rest = modulus // shared
        lift = (remainder - number) // shared * pow(product // shared, -1, rest)
        number += product * (lift % rest)
        product *= rest
    return number
