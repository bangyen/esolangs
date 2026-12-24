r"""Walk a state machine over the inputs, one step in a three-row loop.

State ``s`` is an odd code ``d``.  With ``c`` the character read, 48 or 49,
the next state's code is ``N % (c + 2d)``: one ``N`` holds every move, by the
Chinese remainder theorem.  Cells -1, 0 and 1 hold a counter, ``d`` and ``N``::

    "<d>><N>          \
    /<%$}<{\!  <n><</
    \>{ ...  (?/<T>{>:#

The steps start at the counter: ``>{,++{>{<}$%<(``, the loop left once it is 0.
Accepting codes come last, over half the largest, so ``d // T`` is the answer.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import count
from math import gcd

from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at
from esolangs.runtime.memory import format_integer

#: Read into the state's cell, take ``N`` by the modulus, count down.
_STEP = ">{,++{>{<}$%<("
#: The step's commands on the westward row; the rest are one shorter.
_WEST = 8


def codes(states: int, accepting: int) -> list[int]:
    """Return the states' codes, the accepting ones last.

    The odd numbers from the least start on, each whose moduli ``2d + 48`` and
    ``2d + 49`` share no factor but 2 with an earlier code's.  Odd codes agree
    modulo 2, so every table of moves has its ``N``; it holds codes under the
    least modulus.
    """
    for start in count(1, 2):
        found: list[int] = []
        moduli: list[int] = []
        for code in range(start, 2 * start + 48, 2):
            pair = (2 * code + 48, 2 * code + 49)
            if all(gcd(one, old) <= 2 for one in pair for old in moduli):
                found.append(code)
                moduli += pair
                if len(found) == states:
                    if found[-1] < 2 * found[-accepting]:
                        return found
                    break
    raise AssertionError  # pragma: no cover - the starts are unbounded


def walked(table: str, essential: Sequence[int], arity: int) -> str | None:
    """Return the walk from the first essential input to the last, if any.

    Ignored inputs before and after it are read outside the loop, all of them
    ahead of the answer.
    """
    first, last = essential[0], essential[-1] + 1
    found = machine(read_at(table, [*range(first, last)], arity))
    if found is None:
        return None
    answers = [bool(answer) for answer in found.answers]
    order = sorted(range(len(answers)), key=answers.__getitem__)
    ranked = codes(len(order), sum(answers))
    code = dict(zip(order, ranked, strict=True))
    number, product = 0, 1
    for bit, row in enumerate(found.moves):
        for state, to in enumerate(row):
            if to is None:
                continue
            modulus = 2 * code[state] + 48 + bit
            shared = gcd(product, modulus)
            rest = modulus // shared
            lift = (code[to] - number) // shared * pow(product // shared, -1, rest)
            number += product * (lift % rest)
            product *= rest
    # The least divisor that keeps rejecting codes at 0 and accepting ones at 1.
    rejecting = len(order) - sum(answers)
    divisor = max(ranked[rejecting - 1] + 1, ranked[-1] // 2 + 1)
    return _drawn(
        f'"{"," * first}{code[found.start]}>{format_integer(number)}',
        f"<<{last - first}",
        f"{',' * (arity - last)}{divisor}{{>:#",
    )


def _drawn(head: str, counter: str, tail: str) -> str:
    """Draw the loop under ``head``, whose row turns into the westward one."""
    west, east = _STEP[:_WEST], _STEP[_WEST:]
    width = max(len(head) + 1, _WEST + 4 + len(counter))
    return "\n".join(
        (
            head.ljust(width - 1) + "\\",
            f"/{west[::-1]}\\!{counter[::-1].rjust(width - _WEST - 4)}/",
            f"\\{east.rjust(_WEST - 1)}?/{tail}",
        )
    )


def area(program: str) -> int:
    """Return the cells of the box round ``program``, a line break one a row."""
    rows = program.split("\n")
    return (max(map(len, rows)) + 1) * len(rows) - 1
