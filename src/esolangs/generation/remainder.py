"""Hold a state machine's moves in one number, read back by remainders.

State ``s`` is an odd code ``d``, and reading a bit takes it to
``N % (2d + offset + bit)``: a generator with one remainder a step needs no
other table.  ``N`` comes from the Chinese remainder theorem.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import cache
from math import gcd

#: The first codes tried: every odd number to 64, then 32 to each power of two.
#: 63 states need no start past 2,625.
_STARTS = (
    *range(1, 64, 2),
    *(part << shift | 1 for shift in range(1, 8) for part in range(32, 64)),
)


@cache
def codes(
    states: int, accepting: int, offset: int, *, power: bool = False
) -> tuple[int, ...]:
    """Return the states' codes, increasing, the accepting ones last.

    First fit from the least of a fixed list of starts that has room: the odd
    numbers whose moduli ``2d + offset`` and one more share no factor but 2 with
    an earlier code's.  Odd codes agree modulo 2, so every table of moves has its
    ``N``; it holds codes under the least modulus.  Accepting codes stay under
    twice their first; with ``power``, a power of two lies between them and the
    rejecting ones.
    """
    rejecting = states - accepting
    for start in _STARTS:
        middle = 1 << start.bit_length()
        found: list[int] = []
        product = 1
        for code in range(start, 2 * start + offset, 2):
            if power and (code > middle) != (len(found) >= rejecting):
                continue
            moduli = (code + offset // 2) * (2 * code + offset + 1)
            if gcd(moduli, product) == 1:
                found.append(code)
                product *= moduli
                if len(found) == states:
                    if code < 2 * found[rejecting]:
                        return tuple(found)
                    break
    raise AssertionError  # pragma: no cover - a test runs every count of states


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
