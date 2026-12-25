"""Blindfolded Arithmetic Boolean program generator: shift the table by the row.

Straight-line code, run once.  ``b`` is built as the integer whose bit ``r`` is
entry ``r`` of the table, from the top down.  The input ``i`` is the row plus
one, so ``i - 1`` is the row; each input's bit, last first, divides ``b`` by
``1 + bit`` squared up to 2 to the input's weight, and an ignored input is
dropped unused.  A row's index is the sum of its inputs' weights, so inputs the
table cannot tell apart share one and the table is as long as the sums are many
(:func:`~esolangs.generation.projection.signed_lookups`): a negative weight
divides on a 0.  ``i`` becomes ``b``'s low bit, and ``e = e / e`` on a zeroed
``e`` halts and prints it.

``b`` doubles and adds 1 for each entry, or shifts by 1, 4 or 6 of them and
adds 5s, 16s and 25s (:func:`_digits`).

A table few states answer may instead rerun the program once an input, each run
taking the state to a remainder of one integer
(:mod:`esolangs.languages.blindfolded_arithmetic.walk`).

Size:
    O(T) text; constants use 11 chars and two commands.
    n=4 parity: 209 chars, n=10 parity: 245 chars, n=10 random 1847: 3,623 chars.
"""

from collections.abc import Iterator, Sequence
from functools import cache

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights, signed_lookups
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.blindfolded_arithmetic.walk import walked
from esolangs.runtime._program import Program


def _bits(rows: str) -> list[str]:
    """Return the code leaving ``b`` = the number whose bit ``r`` is ``rows[r]``.

    ``b`` starts at 0; ``a`` and ``c`` hold 1 and 2 on exit.
    """
    code = ["a=i/i", "c=a+a"]
    for entry in reversed(rows):
        code += ["b=b+b"] + ["b=b+a"] * int(entry)
    return code


#: Entries a shift may take, and its code; the digits' registers.
_SHIFTS = {1: "b=b+b", 4: "b=b*e", 6: "b=b*d"}
_REGISTERS = ("a=i/i", "c=a+a", "d=c+c", "a=a+d", "e=d*d", "d=d*e", "c=a*a")
#: Carries between windows.
_CARRIES = range(-2, 3)


def _digit(value: int) -> list[str]:
    """Spell ``value`` as 16s, 25s and 5s: 16 is 1 mod 5, so -2..2 16s leave 5s."""
    sixteens = (value + 2) % 5 - 2
    fives = (value - 16 * sixteens) // 5
    twentyfives = (abs(fives) + 2) // 5 * (1 if fives >= 0 else -1)
    counts = (twentyfives, "c"), (sixteens, "e"), (fives - 5 * twentyfives, "a")
    return [
        f"b=b{'+' if count > 0 else '-'}{register}"
        for count, register in counts
        for _ in range(abs(count))
    ]


@cache
def _moves(width: int, value: int) -> list[tuple[int, int]]:
    """Return each carry out of a window holding ``value``, and its price."""
    return [(out, 1 + len(_digit(value - (out << width)))) for out in _CARRIES]


def _digits(rows: str) -> list[str]:
    """Return :func:`_bits`'s number in windows, each as wide as some shift.

    A window holds its bits and a carry in, less its own carry out, as signed
    registers.  One pass from the high end keeps the cheapest cut for each carry
    into a place.  ``d`` and ``e`` are left at 64 and 16.
    """
    number = int(rows[::-1], 2)
    size = number.bit_length()
    window = f"{number:0{size}b}"[::-1] + "0" * max(_SHIFTS)
    #: By place, then carry in: the price, the width taken and the carry out.
    best: list[dict[int, tuple[int, int, int]]] = [{} for _ in range(size)]
    top = {carry: (len(_digit(carry)), 0, 0) for carry in _CARRIES}
    best += [top] * max(_SHIFTS)
    for at in reversed(range(size)):
        lows = [(w, int(window[at : at + w][::-1], 2)) for w in _SHIFTS]
        for carry in _CARRIES:
            best[at][carry] = min(
                (best[at + width][out][0] + price, width, out)
                for width, low in lows
                for out, price in _moves(width, low + carry)
            )
    steps: list[list[str]] = []
    at = carry = 0
    while at < size:
        _, width, out = best[at][carry]
        low = int(window[at : at + width][::-1], 2)
        steps.append([_SHIFTS[width], *_digit(low + carry - (out << width))])
        at, carry = at + width, out
    steps.append(_digit(carry))
    code = [line for step in reversed(steps) for line in step]
    return [*_REGISTERS, *code, "a=i/i", "c=a+a"]


def _numbers(rows: str) -> Iterator[tuple[list[str], dict[int, str]]]:
    """Yield each code for ``b``, and the registers it leaves, by log2."""
    held = {0: "a", 1: "c"}
    yield _bits(rows), held
    if code := _digits(rows):
        yield code, held | {4: "e", 6: "d"}


def _lookup(weights: Sequence[int], table: str) -> str:
    """Return the program printing ``table`` at the sum of the inputs' weights.

    A bit's divisor starts at ``1 + bit`` and squares to 1 or ``2^(2^j)``, so a
    weight costs a square a place and a division a set place.  The counter and
    its quotient alternate registers.
    """
    code = ["i=i-a"]
    counter, half = "i", "d"
    first = next(k for k, weight in enumerate(weights) if weight)
    for weight in reversed(weights[first:]):
        if not weight:
            code.append(f"{counter}={counter}/c")
            continue
        code.append(f"{half}={counter}/c")
        code += [f"{counter}={counter}-{half}"] * 2
        # A negative weight counts the zeros.
        code.append(
            f"{counter}={counter}+a" if weight > 0 else f"{counter}=c-{counter}"
        )
        for place, bit in enumerate(f"{abs(weight):b}"[::-1]):
            code += [f"{counter}={counter}*{counter}"] * (place > 0)
            code += [f"b=b/{counter}"] * (bit == "1")
        counter, half = half, counter
    number = min((number for number, _ in _numbers(table)), key=len)
    return ";".join([*number, *code, "e=b/c", "e=e*c", "i=b-e", "e=e-e", "e=e/e"])


def blindfolded_arithmetic(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for input ``row + 1``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "i=i-i;i=i/a" if bit == "0" else "i=i/i;i=i/a"
    plain = input_weights(truth_table, n)
    # An entry costs about three characters, and a weight a few in all.
    least = min((plain, *signed_lookups(plain)), key=lambda lookup: len(lookup.table))
    programs = [_lookup(*least)]
    if (walk := walked(truth_table, n, _numbers)) is not None:
        programs.append(walk)
    return min(programs, key=len)


def blindfolded_arithmetic_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return blindfolded_arithmetic(request.table)
