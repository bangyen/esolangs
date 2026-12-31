"""Blindfolded Arithmetic Boolean program generator: shift the table by the row.

Straight-line code, run once.  ``b`` is built as the integer whose bit ``r`` is
entry ``r`` of the table, from the top down.  The input ``i`` is one positive
integer, a 1 and then the bits as decimal digits (1, 0, 1 is 1101), so a digit,
last first, is ``u - 10 (u / 10)``.  Each input's bit divides ``b`` by ``1 + bit``
squared up to 2 to the input's weight, and an ignored input's digit is dropped
unused.  A row's index is the sum of its inputs' weights, so inputs the table
cannot tell apart share one and the table is as long as the sums are many
(:func:`~esolangs.generation.projection.signed_lookups`): a negative weight
divides on a 0.  Or each used bit squares ``e``, doubling it on a 1, so ``b``
divides once by 2 to the row's used bits reversed: about seven instructions an
input, against n(n-1)/2 squarings.  ``i`` becomes ``b``'s low bit, and
``e = e / e`` on a zeroed ``e`` halts and prints it.

``b`` doubles and adds 1 for each entry, or multiplies by 27, 30, 32 or 41 and
adds the same four registers, whichever leaves the shortest digit
(:func:`_digits`).

The program reruns until a zero divisor, so the Horner reading may instead be
one fixed step run once a digit, the leading 1 last, rebuilding ``b`` each run
(:func:`_looped`): steps rise n + 1 times, to O(T log T).  A table few states
answer may instead rerun the program once an input, each run taking the state
to a remainder of one integer
(:mod:`esolangs.languages.blindfolded_arithmetic.walk`).

Size:
    O(T) text; constants use 11 chars and two commands.
    n=4 parity: 239 chars, n=10 parity: 371 chars, n=10 random 1847: 2,723 chars.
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


def _tens(rows: str) -> Iterator[tuple[list[str], dict[int, str], list[str]]]:
    """Yield each code for ``b``, the registers it leaves, and code setting ``c`` = 10.

    :func:`_bits` leaves ``a`` = 1 and ``c`` = 2; :func:`_digits` also ``d`` = 32
    and ``e`` = 27.
    """
    for code, held in _numbers(rows):
        yield (
            code,
            held,
            ["c=d-e", "c=c+c"] if 5 in held else ["c=c+c", "c=c+a", "c=c+c"],
        )


#: ``i`` becomes ``b``'s low bit, and ``e = e / e`` on a zeroed ``e`` halts.
_TAIL = ("e=b/c", "e=e*c", "i=b-e", "e=e-e", "e=e/e")


def _lookup(weights: Sequence[int], table: str) -> str:
    """Return the program printing ``table`` at the sum of the inputs' weights.

    The input's digits are read last first: a digit is ``u - 10 (u / 10)``.  A
    bit's divisor starts at ``1 + bit`` and squares to 1 or ``2^(2^j)``, so a
    weight costs a square a place and a division a set place.  The counter and
    its quotient alternate registers; the digits above the first used input,
    and the leading 1, are never read.
    """
    best = None
    for number, _, ten in _tens(table):
        code = [*number, *ten]
        counter, half = "i", "d"
        first = next(k for k, weight in enumerate(weights) if weight)
        for weight in reversed(weights[first:]):
            if not weight:
                code.append(f"{counter}={counter}/c")
                continue
            code += [f"{half}={counter}/c", f"e={half}*c", f"{counter}={counter}-e"]
            # A negative weight counts the zeros.
            code += (
                [f"{counter}={counter}+a"]
                if weight > 0
                else [f"{counter}=a-{counter}", f"{counter}={counter}+a"]
            )
            for place, bit in enumerate(f"{abs(weight):b}"[::-1]):
                code += [f"{counter}={counter}*{counter}"] * (place > 0)
                code += [f"b=b/{counter}"] * (bit == "1")
            counter, half = half, counter
        text = ";".join([*code, "c=a+a", *_TAIL])
        if best is None or len(text) < len(best):
            best = text
    assert best is not None
    return best


def _horner(weights: Sequence[int], table: str) -> str:
    """Return the program printing ``table`` at the row's used bits read by Horner.

    Each used input, last first, takes its digit and squares ``e``, doubling it
    on a 1, so ``e`` ends as 2 to the entry: the used bits read backwards.  ``b``
    divides by it once.  The first input's digit is the counter less 10, the
    leading 1 above it.  An ignored input below the last used one is never read.
    """
    n = len(weights)
    used = [k for k in reversed(range(n)) if weights[k]]
    entries = ["0"] * (1 << len(used))
    for row, answer in enumerate(table):
        bits = [row >> (n - 1 - k) & 1 for k in used]
        entries[sum(bit << place for place, bit in enumerate(bits[::-1]))] = answer
    best = None
    for number, _, ten in _tens("".join(entries)):
        code = [*number, *ten]
        counter, other = "i", "d"
        started = False
        for k in range(n - 1, used[-1] - 1, -1):
            if not weights[k]:
                code.append(f"{counter}={counter}/c")
                continue
            if k == 0:
                # The counter is 10 plus this bit.
                code += (
                    [f"a={counter}-c", "e=e*e", "a=a*e", "e=e+a"]
                    if started
                    else [f"e={counter}-c", "e=e+a"]
                )
            else:
                code += [f"{other}={counter}/c"]
                code += (
                    [f"a={other}*c", f"a={counter}-a", "e=e*e", "a=a*e", "e=e+a"]
                    if started
                    else [f"e={other}*c", f"e={counter}-e", "e=e+a"]
                )
                counter, other = other, counter
            started = True
        text = ";".join([*code, "c=c/c", "c=c+c", "b=b/e", *_TAIL])
        if best is None or len(text) < len(best):
            best = text
    assert best is not None
    return best


def _reversed_rows(table: str, n: int) -> str:
    """Return the table with its inputs in reverse order."""
    return "".join(table[int(f"{row:0{n}b}"[::-1], 2)] for row in range(1 << n))


def _width(n: int) -> int:
    """Return log2 of ``W``, the power of two over the largest input, 1 and n ones."""
    return int("1" * (n + 1)).bit_length()


#: One run a digit: ``i`` holds ``E * W`` plus the digits unread ``u``, for
#: ``E`` 2 to the bits read, and ``W`` in ``c``.  The digit is ``u - 10 (u / 10)``,
#: with ``a`` a copy of ``u`` restored to 1 after.
_STEP = (
    # E in d, the digits unread in i; only the first run finds E = 0, and E = 1.
    *("d=i/c", "e=d*c", "i=i-e", "e=d+a", "e=a/e", "d=d+e"),
    # Ten in e; the digit in a, the digits above it in i.
    *("e=a+a", "e=e+e", "e=e+a", "e=e+e", "a=i*a", "i=i/e", "e=e*i", "a=a-e"),
    # E squared, doubled on a 1; the table over E in e, the next i in b.
    *("d=d*d", "e=d*a", "d=d+e", "a=i/i", "e=b/d", "b=d*c", "b=b+i"),
    # u = 1 after the last digit: i - a is the zero divisor, and otherwise
    # a / d is 0 and i is restored.
    *("d=i-a", "c=a+a", "i=e/c", "i=i*c", "i=e-i", "a=a/d", "i=b+a"),
)


def _looped(table: str, n: int) -> str:
    """Return the program reading one digit a run, the table rebuilt each run.

    The program reruns until a zero divisor, so one fixed step stands for one an
    input, the last first: ``b`` divides by 2 to the bits read, and the run that
    finds the leading 1 alone halts on ``i`` = the table's low bit.
    """
    # E reads the last input as its top bit.
    rows = _reversed_rows(table, n)
    return min(
        (
            ";".join(["b=b-b", *build, *_power(_width(n), held), *_STEP])
            for build, held in _numbers(rows)
        ),
        key=len,
    )


def blindfolded_arithmetic(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the input 1 and the bits."""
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
