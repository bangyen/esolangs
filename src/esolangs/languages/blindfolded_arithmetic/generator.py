"""Blindfolded Arithmetic Boolean program generator: shift the table by the row.

Straight-line code, run once.  ``b`` is built as the integer whose bit ``r`` is
entry ``r`` of the table, from the top down.  The input ``i`` is the row plus
one, so ``i - 1`` is the row; each input's bit, last first, divides ``b`` by
``1 + bit`` squared up to 2 to the input's weight, and an ignored input is
dropped unused.  A row's index is the sum of its inputs' weights, so inputs the
table cannot tell apart share one and the table is as long as the sums are many
(:func:`~esolangs.generation.projection.signed_lookups`): a negative weight
divides on a 0.  Or the counter keeps the bits unread plus one, and each used
bit squares ``e``, doubling it on a 0, so ``b`` divides once by 2 to the row's
used bits complemented and reversed: about six instructions an input, against
n(n-1)/2 squarings.  ``i`` becomes ``b``'s low bit, and ``e = e / e`` on a zeroed
``e`` halts and prints it.

``b`` doubles and adds 1 for each entry, or multiplies by 27, 30, 32 or 41 and
adds the same four registers, whichever leaves the shortest digit
(:func:`_digits`).

The program reruns until a zero divisor, so the Horner reading may instead be
one fixed step run once an input and once more, rebuilding ``b`` each run
(:func:`_looped`): steps rise n + 1 times, to O(T log T).  A table few states
answer may instead rerun the program once an input, each run taking the state
to a remainder of one integer
(:mod:`esolangs.languages.blindfolded_arithmetic.walk`).

Size:
    O(T) text; constants use 11 chars and two commands.
    n=4 parity: 209 chars, n=10 parity: 251 chars, n=10 random 1847: 2,735 chars.
"""

from collections.abc import Iterator, Sequence
from functools import cache, partial
from itertools import product
from math import prod
from operator import itemgetter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import input_weights, signed_lookups
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.blindfolded_arithmetic.walk import _power, walked
from esolangs.runtime._program import Program


def _bits(rows: str) -> list[str]:
    """Return the code leaving ``b`` = the number whose bit ``r`` is ``rows[r]``.

    ``b`` starts at 0; ``a`` and ``c`` hold 1 and 2 on exit.
    """
    code = ["a=i/i", "c=a+a"]
    for entry in reversed(rows):
        code += ["b=b+b"] + ["b=b+a"] * int(entry)
    return code


#: Registers that both multiply and add, and the code setting them.
_FACTORS = {"a": 30, "c": 41, "d": 32, "e": 27}
_REGISTERS = ("a=i/i", "d=a+a", "a=a+d", "c=a*a", "e=a*c", "a=a+e", "d=a+d", "c=d+c")
#: Times a block multiplies by each, and the most registers a digit sums.
_TIMES, _SUM = 4, 4


@cache
def _sums() -> dict[int, tuple[str, ...]]:
    """Spell each number the fewest signed registers add up to."""
    spelled: dict[int, tuple[str, ...]] = {0: ()}
    for _ in range(_SUM):
        for value, code in list(spelled.items()):
            for name, held in _FACTORS.items():
                spelled.setdefault(value + held, (*code, f"b=b+{name}"))
                spelled.setdefault(value - held, (*code, f"b=b-{name}"))
    return spelled


#: The multiplications a block has made: its times by each register.
type _Made = tuple[int, ...]
#: A step into a count: the count before and the register multiplied.
type _Edge = tuple[_Made, str]
#: A way to a carry: its price, the carry, the step to it, the carry before and
#: the digit added.
type _Way = tuple[int, int, _Edge, int, int]


@cache
def _residues() -> dict[str, list[list[tuple[int, int]]]]:
    """By register and remainder, the digits taking the fewest, with their price."""
    by_factor = {}
    for name, factor in _FACTORS.items():
        digits: list[list[tuple[int, int]]] = [[] for _ in range(factor)]
        for value, code in _sums().items():
            same = digits[value % factor]
            if not same or len(code) + 1 == same[0][1]:
                same.append((value, len(code) + 1))
        by_factor[name] = digits
    return by_factor


@cache
def _moves(name: str, value: int) -> tuple[tuple[int, int, int], ...]:
    """Return each carry out of ``value`` times ``name``, its price and digit.

    ``value`` is the quotient's remainder plus the carry: the rest of the
    quotient divides out exactly, so it alone fixes the digit and the carry on.
    """
    factor = _FACTORS[name]
    return tuple(
        ((value - digit) // factor, more, digit)
        for digit, more in _residues()[name][value % factor]
    )


@cache
def _block() -> dict[_Made, tuple[int, list[_Edge]]]:
    """Return the product at each count in a block, fewest first, and its steps in."""
    order = sorted(product(range(_TIMES + 1), repeat=len(_FACTORS)), key=sum)
    into: dict[_Made, list[_Edge]] = {made: [] for made in order}
    for made in order:
        for at, name in enumerate(_FACTORS):
            if made[at] < _TIMES:
                into[(*made[:at], made[at] + 1, *made[at + 1 :])].append((made, name))
    return {
        made: (prod(map(pow, _FACTORS.values(), made)), into[made]) for made in order
    }


#: :func:`_moves` by register.
_MOVES = {name: partial(_moves, name) for name in _FACTORS}


def _offers(heres: dict[_Made, tuple[int, list[_Way]]], edge: _Edge) -> list[_Way]:
    """Return the ways along ``edge`` from each way before it, in order.

    One line, so a line tracer counts the comprehension once, not once a way.
    """
    quotient, here = heres[edge[0]]
    moves, low = _MOVES[edge[1]], quotient % _FACTORS[edge[1]]
    return [(w[0] + m, o, edge, w[1], d) for w in here for o, m, d in moves(low + w[1])]


def _digits(rows: str) -> list[str]:
    """Return :func:`_bits`'s number as ``b = b * register + digit`` steps.

    The registers have small common factors, so each leaves its own remainder,
    and a step may take the one with the shortest digit.  Multiplications in
    either order leave one quotient but for a small carry, so a pass over the
    multiplications made, in blocks of :data:`_TIMES` by each register, keeps the
    cheapest way to each carry: the first of the cheapest, carries kept in the
    order first reached.
    """
    number = int(rows[::-1], 2)
    first, last = (0,) * len(_FACTORS), (_TIMES,) * len(_FACTORS)
    block, _ = _block()[last]
    sums = _sums()
    price_of, carry_of = itemgetter(0), itemgetter(1)
    #: By block, multiplications and carry: the way to it.
    best: list[dict[_Made, dict[int, _Way]]] = []
    prices = {0: 0}
    end: tuple[int, _Made, int, int] | None = None
    while end is None:
        # The part below a block's end, wide enough for a quotient at that end.
        low = number % (block << 40)
        ways: dict[_Made, dict[int, _Way]] = {}
        best.append(ways)
        #: By count, its quotient and its ways on.
        heres: dict[_Made, tuple[int, list[_Way]]] = {}
        for made, (scale, into) in _block().items():
            quotient = low // scale
            if made == first:
                start = ((), "")
                ways[made] = {c: (p, c, start, 0, 0) for c, p in prices.items()}
            else:
                offers = [way for edge in into for way in _offers(heres, edge)]
                ranked = sorted(offers, key=price_of)
                ranked.reverse()
                # Carries in the order first reached, each the first of its cheapest.
                kept = dict(zip(map(carry_of, ranked), ranked, strict=True))
                ways[made] = {c: kept[c] for c in dict.fromkeys(map(carry_of, offers))}
            here = list(ways[made].values())
            if low == number:
                for price, carry, *_ in here:
                    top = quotient + carry
                    if top in sums and (end is None or price + len(sums[top]) < end[0]):
                        end = price + len(sums[top]), made, carry, top
            if end is not None:
                here = [way for way in here if way[0] < end[0]]
            heres[made] = quotient, here
        number //= block
        # Prices count from the cheapest, so a block's stay small integers.
        least = min((way[0] for way in ways[last].values()), default=0)
        prices = {carry: way[0] - least for carry, way in ways[last].items()}
    _, made, carry, top = end
    code = [*_REGISTERS, *sums[top]]
    for ways in reversed(best):
        while made != first:
            _, _, (made, name), carry, digit = ways[made][carry]
            code += [f"b=b*{name}", *sums[digit]]
        made = last
    return [*code, "a=i/i", "c=a+a"]


def _numbers(rows: str) -> Iterator[tuple[list[str], dict[int, str]]]:
    """Yield each code for ``b``, and the registers it leaves, by log2."""
    held = {0: "a", 1: "c"}
    yield _bits(rows), held
    if code := _digits(rows):
        yield code, held | {5: "d"}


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


def _horner(weights: Sequence[int], table: str) -> str:
    """Return the program printing ``table`` at the row's used bits read by Horner.

    The counter ``i`` stays the bits unread plus one.  Each used input, last
    first, takes ``d = 1 - bit`` in three instructions and squares ``e``, times 2
    on a 0, so ``e`` ends as 2 to the entry: the used bits complemented and read
    backwards.  ``b`` divides by it once.  An ignored input below the last used
    one is never read.
    """
    used = [k for k in reversed(range(len(weights))) if weights[k]]
    entries = ["0"] * (1 << len(used))
    n = len(weights)
    for row, answer in enumerate(table):
        bits = [row >> (n - 1 - k) & 1 for k in used]
        entries[sum((1 - bit) << place for place, bit in enumerate(bits[::-1]))] = (
            answer
        )
    code = min((number for number, _ in _numbers("".join(entries))), key=len)
    for k in range(n - 1, used[-1] - 1, -1):
        if not weights[k]:
            code += ["d=i/c", "i=i-d"]
        elif k == 0 and k != used[0]:
            # The counter is this bit plus one.
            code += ["d=c-i", "e=e*e", "d=d*e", "e=e+d"]
        else:
            code += ["d=i/c", "i=i-d", "d=i-d"]
            code += ["e=d+a"] if k == used[0] else ["e=e*e", "d=d*e", "e=e+d"]
    code += ["b=b/e", "e=b/c", "e=e*c", "i=b-e", "e=e-e", "e=e/e"]
    return ";".join(code)


#: One Horner step: ``i`` holds ``E * W`` plus the bits unread over a 1, for
#: ``E`` 2 to the bits read, top first, and ``W = 2^(n + 1)`` in ``c``.
_STEP = (
    # E in d, the bits unread in i, shifted to bring the next bit to the top.
    *("d=i/c", "e=d*c", "i=i-e", "i=i+i"),
    # Only the first run finds E = 0: a 1 over the row, and E = 1.
    *("e=d+a", "e=a/e", "i=i-e", "d=d+e"),
    # The bit read in e, then E squared, doubled on a 1.
    *("e=i/c", "e=e*c", "i=i-e", "e=e/c", "d=d*d", "e=e*d", "d=d+e"),
    # The table over E in e, the next i in b; 2 * unread - W is 0 after the last
    # bit, and otherwise a / d is 0 and i is restored.
    *("e=b/d", "b=d*c", "b=b+i", "d=i+i", "d=d-c", "c=a+a"),
    *("i=e/c", "i=i*c", "i=e-i", "a=a/d", "i=b+a"),
)


def _looped(table: str, n: int) -> str:
    """Return the program reading one bit a run, the table rebuilt each run.

    The program reruns until a zero divisor, so one fixed Horner step stands for
    one an input: ``b`` divides by 2 to the bits read, and the run after the last
    halts on ``i`` = the table's low bit.
    """
    return min(
        (
            ";".join(["b=b-b", *build, *_power(n + 1, held), *_STEP])
            for build, held in _numbers(table)
        ),
        key=len,
    )


def blindfolded_arithmetic(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for input ``row + 1``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "i=i-i;i=i/a" if bit == "0" else "i=i/i;i=i/a"
    plain = input_weights(truth_table, n)
    # An entry costs about three characters, and a weight a few in all.
    least = min((plain, *signed_lookups(plain)), key=lambda lookup: len(lookup.table))
    programs = [
        _lookup(*least),
        _horner(plain.weights, truth_table),
        _looped(truth_table, n),
    ]
    if (walk := walked(truth_table, n, _numbers)) is not None:
        programs.append(walk)
    return min(programs, key=len)


def blindfolded_arithmetic_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return blindfolded_arithmetic(request.table)
