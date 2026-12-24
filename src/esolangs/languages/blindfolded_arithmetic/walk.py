"""Walk a state machine over the inputs, one step a run of the program.

The program reruns until it divides by zero, so it is one step.  ``i`` holds
``d * W`` plus the bits unread, a 1 under them, for the state's odd code ``d``
and ``W = 2^(n + 2)``.  ``2i / W`` is then ``2d`` plus the next bit, the modulus
that takes ``N`` to the next code (:mod:`esolangs.generation.remainder`).

The first run finds ``i = row + 1`` and the quotient 0.  Only then is
``1 / (quotient + 1)`` a 1, which leaves ``2 * row + 1`` unread and makes the
modulus a power of two; ``N`` leaves by it a state that a 0, the top unread
bit, takes to the start.  Once the 1 is alone, ``2 * unread - W`` is the zero
divisor, and ``i`` holds the code over a power of two: the answer.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from itertools import count
from math import gcd

from esolangs.generation.machine import machine
from esolangs.generation.remainder import codes, residues

#: The most states tried: codes for 95 take 106 s to find.
_STATES = 40


def _split(rejecting: int, accepting: int, last: int) -> int:
    """Return the power of two that divides rejecting codes to 0, others to 1."""
    power = 1 << last.bit_length() - 1
    return power if rejecting < power <= accepting else 0


def walked(
    table: str, n: int, bases: Mapping[tuple[int, int], Callable[[str], list[str]]]
) -> str | None:
    """Return the shortest walk, if a machine is found.

    ``bases`` build a number, its bits given lowest first, into ``b`` from 0;
    each leaves a = 1, c = 2 and d and e the powers of two that name it.
    """
    if (found := machine(table, _STATES)) is None:
        return None
    answers = [bool(answer) for answer in found.answers]
    # The start's code sets the first modulus: the least of its kind.
    order = sorted(range(len(answers)), key=lambda s: (answers[s], s != found.start))
    ranked = codes(len(order), sum(answers), 0, _split)
    code = dict(zip(order, ranked, strict=True))
    moves = [
        (2 * code[state] + bit, code[to])
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    ]
    start = code[found.start]
    before = [code[s] for s, to in enumerate(found.moves[0]) if to == found.start]
    if before:
        first = min(before)
    else:
        first = next(
            code
            for code in count(start // 2 + 1 | 1, 2)
            if all(gcd(2 * code, modulus) <= 2 for modulus, _ in moves)
        )
        moves.append((2 * first, start))
    doublings = first.bit_length()
    number = residues([*moves, (1 << doublings, first)])
    divisor = _split(ranked[-sum(answers) - 1], ranked[-sum(answers)], ranked[-1])
    return min(
        (
            ";".join(
                [
                    "b=b-b",
                    *build(f"{number:b}"[::-1]),
                    *_power(n + 2, {0: "a", 1: "c", powers[0]: "d", powers[1]: "e"}),
                    # The modulus in d, the bits unread in i.
                    *("i=i+i", "d=i/c", "e=d*c", "i=i-e"),
                    *("e=d+a", "e=a/e", "i=i-e", *["e=e+e"] * doublings, "d=d+e"),
                    # The next code in e, the next i in b.
                    *("e=b/d", "e=e*d", "e=b-e", "b=e*c", "b=b+i"),
                    *("d=i+i", "d=d-c"),
                    *_power(divisor.bit_length() - 1, {0: "a"}),
                    *("i=e/c", "d=a/d", "i=b*a"),
                ]
            )
            for powers, build in bases.items()
        ),
        key=len,
    )


def _power(log: int, held: Mapping[int, str]) -> list[str]:
    """Return the code leaving ``2^log`` in ``c``, from registers ``held`` by log."""
    if log in held and held[log] == "c":
        return []
    pairs = [(low, log - low) for low in held if log - low in held]
    if pairs:
        low, high = pairs[0]
        return [f"c={held[low]}*{held[high]}"]
    if log == 1:
        return ["c=a+a"]
    # c is overwritten: the rest of the way it only doubles, squares or
    # takes a register that stays.
    kept = {place: name for place, name in held.items() if name != "c"}
    ways = [[*_power(log - 1, held), "c=c+c"]]
    if log % 2 == 0:
        ways.append([*_power(log // 2, held), "c=c*c"])
    ways += [
        [*_power(log - place, held), f"c=c*{name}"]
        for place, name in kept.items()
        if 1 < place < log
    ]
    return min(ways, key=len)
