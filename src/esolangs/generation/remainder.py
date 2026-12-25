"""Hold a state machine's moves in one number, read back by remainders.

State ``s`` is an odd code ``d``, and reading a bit takes it to
``N % (2d + offset + bit)``: a generator with one remainder a step needs no
other table.  ``N`` comes from the Chinese remainder theorem.
"""

from __future__ import annotations

from collections.abc import Iterable
from functools import cache
from math import gcd, prod


@cache
def codes(
    states: int, accepting: int, offset: int, *, power: bool = False
) -> tuple[int, ...]:
    """Return the states' codes, increasing, the accepting ones last.

    A code's moduli are ``2d + offset`` and one more, and they may share no factor
    but 2 with another code's: odd codes agree modulo 2, so every table of moves
    then has its ``N``.  Codes are under the least modulus, and accepting ones
    under twice their first; with ``power``, a power of two lies between them and
    the rejecting ones.

    One pass goes up the odd numbers until enough fit, and one back down the codes
    found gives each the least number that fits beside the rest.
    """
    rejecting = states - accepting

    def moduli(code: int) -> int:
        return (code + offset // 2) * (2 * code + offset + 1)

    def fits(found: list[int]) -> bool:
        first, last = found[rejecting], found[-1]
        split = 1 << last.bit_length() - 1
        return (
            last < 2 * found[0] + offset
            and last < 2 * first
            and (not power or found[rejecting - 1] < split <= first)
        )

    held: list[int] = []
    found: list[int] = []
    code = -1
    while not found:
        code += 2
        held = [d for d in held if code < 2 * d + offset]
        clashes = [d for d in held if gcd(moduli(d), moduli(code)) > 1]
        # A number takes the place of the one it clashes with, not of more.
        if len(clashes) > 1:
            continue
        held = [d for d in held if d not in clashes] + [code]
        middle = 1 << code.bit_length() - 1
        cut = sum(d < middle for d in held) if power else len(held) - accepting
        chosen = held[max(0, cut - rejecting) : cut + accepting]
        if len(chosen) == states and cut >= rejecting and fits(chosen):
            found = chosen
    for code in reversed(found):
        rest = [d for d in found if d != code]
        product = prod(map(moduli, rest))
        found = next(
            lower
            for least in range(1, code + 2, 2)
            if gcd(moduli(least), product) == 1
            and fits(lower := sorted([*rest, least]))
        )
    return tuple(found)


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
