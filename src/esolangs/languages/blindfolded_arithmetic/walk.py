"""Walk a state machine over the inputs, one step a run of the program.

The program reruns until it divides by zero, so it is one step.  ``i`` holds
``d * V`` plus the digits unread ``u``, for the state's odd code ``d`` and
``V = 10^(n + 1)``; the input is a 1 and then the bits as digits.  Ten times
``u`` brings the next digit over ``V``: ``2d`` plus it is the modulus that takes
``N`` to the next code (:mod:`esolangs.generation.remainder`).

The first run finds ``d = 0`` and reads the leading 1, so its modulus is 1;
``1 / modulus`` is then a 1, which puts a 1 under the digits and makes the
modulus ``2^D + 1``, by which ``N`` leaves the start.  The 1 reaches ``V / 10``
once every digit is read: ``10u - V`` is the zero divisor, and ``i`` holds the
code over a power of two: the answer.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from math import gcd

from esolangs.generation.machine import machine
from esolangs.generation.remainder import codes, residues

#: The most states tried: 120 shortened none of 411 tables (2026-12-25).
_STATES = 40


def walked(
    table: str,
    n: int,
    numbers: Callable[[str], Iterable[tuple[list[str], Mapping[int, str]]]],
) -> str | None:
    """Return the shortest walk, if a machine is found.

    ``numbers`` gives each code building a number, its bits given lowest first,
    into ``b`` from 0, and the registers left holding powers of two, by log2.
    """
    if (found := machine(table, _STATES)) is None:
        return None
    answers = [bool(answer) for answer in found.answers]
    # The start's code sets the first modulus: the least of its kind.
    order = sorted(range(len(answers)), key=lambda s: (answers[s], s != found.start))
    ranked = codes(len(order), sum(answers), 0, power=True)
    code = dict(zip(order, ranked, strict=True))
    moves = [
        (2 * code[state] + bit, code[to])
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    ]
    # The first run reads the leading 1 at code 0, by the modulus 2^D + 1.
    low = max(ranked).bit_length()
    for doublings in range(max(low, 2), low + 16):
        pairs = [*moves, ((1 << doublings) + 1, code[found.start])]
        if _consistent(pairs):
            break
    else:
        return None
    number = residues(pairs)
    return min(
        (
            ";".join(
                [
                    "b=b-b",
                    *build,
                    # Ten in d, V = 10^(n + 1) in c.
                    *("d=a+a", "d=d+d", "d=d+a", "d=d+d", *_tenth(n + 1)),
                    # The code in d, the digits unread in i, times ten.
                    *("d=i/c", "e=d*c", "i=i-e", "e=i+i", "e=e+e", "e=e+i", "i=e+e"),
                    # The digit over V in e: the modulus 2 code + digit in d.
                    *("e=i/c", "d=d+d", "d=d+e", "e=e*c", "i=i-e"),
                    # Only the first run finds code 0: the modulus 2^D + 1.
                    *("e=a/d", "i=i+e", *["e=e+e"] * doublings, "d=d+e"),
                    # The next code in e, the next i in b.
                    *("e=b/d", "e=e*d", "e=b-e", "b=e*c", "b=b+i"),
                    # Ten times the digits unread less V is 0 once all are read.
                    *("d=i+i", "d=d+d", "d=d+i", "d=d+d", "d=d-c"),
                    *_power(ranked[-1].bit_length() - 1, {0: "a"}),
                    *("i=e/c", "d=a/d", "i=b*a"),
                ]
            )
            for build, _ in numbers(f"{number:b}"[::-1])
        ),
        key=len,
    )


def _consistent(pairs: list[tuple[int, int]]) -> bool:
    """Say whether one integer leaves each remainder by its modulus."""
    return all(
        (first - second) % gcd(left, right) == 0
        for i, (left, first) in enumerate(pairs)
        for right, second in pairs[i + 1 :]
    )


def _tenth(power: int) -> list[str]:
    """Return the code leaving ``10^power`` in ``c``, from ``d`` = 10, ``a`` = 1."""
    code = ["c=d*a"]
    for bit in f"{power:b}"[1:]:
        code.append("c=c*c")
        if bit == "1":
            code.append("c=c*d")
    return code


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
