"""Subleq Boolean program generator: a stored table, a sum or a loop.

The base stores a digit a row and moves the load's address by each input's
weight (:mod:`bit_lookup`).  Four routes race it: 32 rows a literal under one
loop that reads every input (:func:`_packed`; n=12 random 8,554 -> 1,557
chars), the whole table one fraction read by the same loop and doubled mod its
denominator (:func:`_fraction`; n=12 random 1,360 chars), a sum of the inputs
at weights of either sign (:mod:`summed_reads`; n=12, ``a < b`` on six bits
each: 375 chars, 2026-12-31), and, where at most 127 states answer, one loop
over the inputs (:func:`_walked`; n=12 divisible by 3: 133 chars); the first
two figures measured 2026-12-28, the walk 2026-12-26.  Ignored inputs are read
and dropped.

Stop: every program stops on a jump to ``-1``, the page's stop ("jumping to
this address (or any other negative address) stops execution"), and none
runs off the end of memory, where the common implementations read zeros and
start again at cell 0.  The package's tests run every program that way.

Size:
    O(T) text, the shortest route; n=10 random 1847: 435
    chars, n=10 parity: 124 chars (the state loop).  A summed read is 6 cells
    an essential input, 3 an ignored one and 3 a change of output by count.
    Constants use 7n+14 chars and n+2 commands; written bits 27 at n=1, 59 at
    n=8, 76 at n=12 (2026-12-31).
"""

from collections.abc import Sequence

from esolangs.generation.bit_lookup import _Image, bit_lookup, read_runs
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.packed_decoder import _sbleq_constant
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.reflow import balance_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.summed_reads import subleq_summed
from esolangs.generation.tape_walk import unbroken_walks
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer


def subleq(truth_table: str, *, fraction: bool = True) -> str:
    """Emit the shortest lookup, sum or loop; constants read and print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit, direct=True)
    routes = [_walked(*walk, n) for walk in unbroken_walks(truth_table, n)]
    for used in readings(truth_table, n):
        weights, kept = input_weights(truth_table, n, essential=used)
        routes.append(bit_lookup(weights, kept, direct=True))
        if len(kept) > 1 << _LOW:
            routes.append(_packed(weights, kept))
        if fraction and len(kept) >= 1 << _FRACTION:
            routes.append(_fraction(weights, kept))
    best = min(routes, key=len)
    summed = subleq_summed(truth_table, n, len(best))
    return best if summed is None else min(best, summed, key=len)


#: Low inputs a literal packs: 32 rows.
_LOW = 5
#: Inputs from which the fraction races: its start remainder folds in the
#: ``2**n - 48`` doublings the row count begins with, so it needs 64 rows.
_FRACTION = 6


def _packed(weights: Sequence[int], table: str) -> str:
    """Return a lookup storing 32 rows a literal, all inputs read by one loop.

    ``row`` starts at 49; doubled, less the byte, an input, it ends at
    ``2**n + 48`` less the row.  Each 32 taken off steps the load to the next
    literal, until 0 to 31 below zero is left: the doublings that bring the
    row's bit to the top.  ``value`` is ``half - 1`` less the literal, so it is
    negative where the top bit is 1; doubled, a 1 loses ``2 * half`` and either
    way ``half - 1`` comes back.

    An ignored input is read and dropped; one between two essential ones ends
    the loop, whose exit then goes to a block that drops it and starts the loop
    again for the next run.
    """
    gaps, runs = read_runs(weights)
    size = 1 << _LOW
    half = 1 << (size - 1)
    image = _Image()
    # The jump over the cells leaves 0 and 1 at zero: a spare and the byte.
    spare, byte = 0, 1
    image.emit(
        0, 0, "drop", 49, -1, half - 1, 48, 1 - runs[0], size, half + 1, 1 - half
    )
    row, less, value, answer, inputs, chunk, one, none = range(3, 11)

    def put(name: str, a: int | str, b: int | str, c: int | str = 0) -> None:
        """Take cell ``a`` from ``b``; a result not positive jumps to ``c``."""
        if name:
            image.mark(name)
        image.emit(a, b, c)

    image.mark("drop")
    image.emit(*(-1, byte, 0) * gaps[0])
    # The byte read into the spare, less the row, is positive: twice the row
    # less the byte comes back.
    put("read", -1, spare)
    put("", row, spare, "twice")
    put("twice", spare, row)
    put("", less, inputs, "read")
    if len(runs) > 1:
        # The exit's target steps on a block each time.
        image.emit(spare, spare)
        leave = len(image.cells)
        image.emit(leave + 1)
        for run in range(1, len(runs)):
            image.emit(*(-1, byte, 0) * gaps[run])
            here = len(image.cells)
            # The count left, 1, less the run is not positive: back to the loop.
            put("", here + 6, leave)
            put("", here + 7, inputs, "read")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*(-1, byte, 0) * gaps[-1])
    put("divide", chunk, row, "load")
    put("", less, "load")
    put("", spare, spare, "divide")
    put("load", "table", value, "decode")
    put("decode", less, row, "shift")
    put("", value, spare, "show")
    put("", less, answer)
    put("show", answer, -1)
    put("", spare, spare, -1)
    put("shift", value, spare, "zero")
    put("", one, spare, "add")
    put("zero", none, spare, "add")
    put("add", spare, value, "again")
    put("again", spare, spare, "decode")
    image.store(table, size)
    return _text(image)


def _text(image: _Image) -> str:
    """Patch every name and print the cells, past CPython's digit cap."""
    for at, name in image.uses:
        image.cells[at] = image.names[name]
    return " ".join(map(format_integer, image.cells))


def _fraction(weights: Sequence[int], table: str) -> str:
    """Return the table as one fraction ``p/q``, read by doubling mod ``q``.

    Row ``r``'s answer is binary digit ``r + 1`` of ``p/q``, the simplest
    fraction in ``[T/2**N, (T+1)/2**N)`` for the table ``T`` of ``N`` rows,
    row 0 its top bit, with ``q`` odd (:func:`_simplest_odd`).  The read loop
    leaves ``row`` at ``48 - N`` less the row number, so ``N - 47`` plus the
    row passes bring it to 1.  Each pass doubles ``v`` and takes ``q`` off
    where that leaves it positive: a binary digit of ``v/q``, and the last
    pass's is the answer.  ``v`` starts at ``p * 2**-(N - 48) mod q``, the
    ``N - 48`` passes beyond the row folded in, so no instruction moves the
    row count's start.

    Cells are unbounded, which the interpreter states as a Decision; Subleq
    has 82 backlinks, so a construction may rest on it.  The cost: ``q`` is at
    most about ``N`` bits, about ``N/2`` on a random table (n=14 ``a > b``:
    4,855 digits, past CPython's cap, so cells print by ``format_integer``),
    and a row runs up to about ``2N`` passes of five or six instructions on
    such cells, where the packed lookup takes ``T/32`` passes on 32-bit ones.
    """
    gaps, runs = read_runs(weights)
    size = len(table)
    p, q = _simplest_odd(int(table, 2), size)
    image = _Image()
    spare, byte = 0, 1
    # Half of q + 1 is a half mod q: no inverse to find.
    start = p * pow((q + 1) // 2, size - 48, q) % q
    image.emit(0, 0, "drop", 47, -1, 48, 1 - runs[0], 0, start, q)
    row, less, answer, inputs, negative, value, divisor = range(3, 10)

    def put(name: str, a: int, b: int, c: int | str | None = 0) -> None:
        """Take cell ``a`` from ``b``; not positive jumps to ``c``, None the next."""
        if name:
            image.mark(name)
        image.emit(a, b, len(image.cells) + 3 if c is None else c)

    image.mark("drop")
    put("", divisor, negative, None)
    image.emit(*(-1, byte, 0) * gaps[0])
    # Read into the spare, the byte less the row is positive from the start
    # at 47: the row comes back doubled less the byte.
    put("read", -1, spare)
    put("", row, spare)
    put("", spare, row, None)
    put("", less, inputs, "read")
    if len(runs) > 1:
        image.emit(spare, spare)
        leave = len(image.cells)
        image.emit(leave + 1)
        for run in range(1, len(runs)):
            image.emit(*(-1, byte, 0) * gaps[run])
            here = len(image.cells)
            put("", here + 6, leave)
            put("", here + 7, inputs, "read")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*(-1, byte, 0) * gaps[-1])
    put("double", spare, spare, None)
    put("", value, spare, None)
    put("", spare, value, None)
    put("", divisor, value, "zero")
    put("", less, row, "double")
    put("", less, answer)
    # Twice ``v`` comes back, harmless after the last one.
    put("zero", negative, value, None)
    put("", less, row, "double")
    put("", answer, -1)
    put("", spare, spare, -1)
    return _text(image)


def _simplest_odd(table: int, size: int) -> tuple[int, int]:
    """Return ``p/q`` in ``[table, table + 1) / 2**size`` with ``q`` odd.

    The simplest fraction in the interval (:func:`_simplest`), its right end
    excluded by taking ``2**-(size + 4)`` off it where it lands there.  An even
    ``q`` takes the first fraction of each side's mediant run ``k p + c`` over
    ``k q + d`` that falls inside, ``c/d`` the Stern-Brocot parent of ``p/q``
    right of it (``c q - p d = 1``, so ``d`` is odd) and ``a/b`` the one left,
    and of the two the smaller odd ``q``.
    """
    low, high, den = table, table + 1, 1 << size
    p, q, c, d = _simplest(low, den, high, den)
    if p * den == high * q:
        p, q, c, d = _simplest(low << 4, den << 4, (high << 4) - 1, den << 4)
    if q & 1:
        return p, q
    # Right of p/q: k p + c over k q + d falls under the end from this k on.
    gap = high * q - p * den
    k = max(1, (c * den - high * d) // gap + 1)
    found = [(k * p + c, k * q + d)]
    a, b = p - c, q - d
    under = p * den - low * q
    if under > 0 and b > 0:
        k = max(1, -((low * b - a * den) // -under))
        found.append((k * p + a, k * q + b))
    inside = [
        (top, bottom)
        for top, bottom in found
        if low * bottom <= top * den < high * bottom and bottom & 1
    ]
    return min(inside, key=lambda pair: pair[1])


def _simplest(an: int, ad: int, bn: int, bd: int) -> tuple[int, int, int, int]:
    """Return the simplest fraction in ``[an/ad, bn/bd]``, by continued fractions.

    Both ends are nonnegative and ``an/ad < bn/bd``.  The fraction shares
    both ends' terms up to the first where one ends or they differ, and takes
    there the least whole number in reach: the end's own term, or one more
    than the lower one.  With ``p/q`` comes its Stern-Brocot parent ``c/d``
    right of it, ``c q - p d = 1``: the last convergent or ``p/q`` less it.
    """
    first, second = _terms(an, ad), _terms(bn, bd)
    at = 0
    while True:
        # Each step turns the ends over, so the lower one alternates.
        lower, upper = (first, second) if at % 2 == 0 else (second, first)
        whole = lower[at]
        if at == len(lower) - 1 or upper[at] > whole:
            top = whole if at == len(lower) - 1 else whole + 1
            break
        at += 1
    h1, h0, k1, k0 = _product(first, 0, at)
    p, q = top * h1 + h0, top * k1 + k0
    if h1 * q - p * k1 == 1:
        return p, q, h1, k1
    return p, q, p - h1, q - k1


#: Bits under which the half-gcd takes one quotient at a time.
_PLAIN = 256

_Matrix = tuple[int, int, int, int]


def _terms(a: int, b: int) -> list[int]:
    """Return every continued-fraction term of ``a/b``, ``b`` positive.

    Wide remainders go through :func:`_half` a half at a time, so the terms
    of a ``T``-bit fraction cost ``T log T`` and not the ``T**2`` of one
    division a term on ``T``-bit numbers.
    """
    whole, rest = divmod(a, b)
    terms = [whole]
    x, y = b, rest
    while y:
        if x.bit_length() >= _PLAIN:
            top, _, u, v = _half(x, y)
            if top:
                terms += top
                x, y = u, v
                continue
        whole, rest = divmod(x, y)
        terms.append(whole)
        x, y = y, rest
    return terms


def _half(a: int, b: int) -> tuple[list[int], _Matrix, int, int]:
    """Return the terms of ``a/b``, ``a > b > 0``, to a remainder of half its bits.

    With the terms come ``M``, ``(a, b) = M (x, y)``, and ``x > y > 0``.
    The top half's terms come first, then those of what they leave, each from
    the leading bits alone (Lehmer, recursively).  Those can run past where
    the whole numbers' terms agree; ``x > y > 0`` after them is exactly when
    they are the whole numbers' first terms, so the last are taken back until
    it holds.
    """
    n = a.bit_length()
    half = n // 2
    terms: list[int] = []
    m00, m01, m10, m11 = 1, 0, 0, 1
    x, y = a, b
    for first in (True, False):
        if n < _PLAIN:
            break
        shift = half if first else 2 * half - x.bit_length()
        if not first and (y.bit_length() <= half or shift <= 0):
            break
        top, (n00, n01, n10, n11), _, _ = _half(x >> shift, y >> shift)
        # ``N``'s determinant is -1 a term: its inverse takes ``(x, y)`` on.
        sign = -1 if len(top) % 2 else 1
        u, v = sign * (n11 * x - n01 * y), sign * (n00 * y - n10 * x)
        while top and not u > v > 0:
            last = top.pop()
            u, v = last * u + v, u
            n00, n01, n10, n11 = n01, n00 - last * n01, n11, n10 - last * n11
        if top:
            terms += top
            m00, m01, m10, m11 = (
                m00 * n00 + m01 * n10,
                m00 * n01 + m01 * n11,
                m10 * n00 + m11 * n10,
                m10 * n01 + m11 * n11,
            )
            x, y = u, v
    while y.bit_length() > half:
        whole, rest = divmod(x, y)
        if not rest:
            break
        terms.append(whole)
        m00, m01, m10, m11 = whole * m00 + m01, m00, whole * m10 + m11, m10
        x, y = y, rest
    return terms, (m00, m01, m10, m11), x, y


def _product(terms: list[int], low: int, high: int) -> _Matrix:
    """Return ``[[h1, h0], [k1, k0]]``, the convergents of ``terms[low:high]``.

    The product of ``[[t, 1], [1, 0]]`` over the terms, split in halves.
    """
    if high - low == 1:
        return terms[low], 1, 1, 0
    if high == low:
        return 1, 0, 0, 1
    middle = (low + high) // 2
    a00, a01, a10, a11 = _product(terms, low, middle)
    b00, b01, b10, b11 = _product(terms, middle, high)
    return (
        a00 * b00 + a01 * b10,
        a00 * b01 + a01 * b11,
        a10 * b00 + a11 * b10,
        a10 * b01 + a11 * b11,
    )


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Return one loop moving a state machine through a table of addresses.

    A state is three cells: its two moves, each the next state's address
    less 48, and its answer.  ``P`` holds the state negated, so subtracting
    the byte read gives the move's address, which is written into the load's
    own operand.  Ignored inputs are read before and after the loop.
    """
    lead, tail = min(used), n - 1 - max(used)
    top = 3 * lead
    # Eight instructions of loop, one an ignored input, three to answer.
    one = top + 24 + 3 * tail + 9
    count, state, byte, zero, base = range(one + 1, one + 6)
    load, leave = top + 15, top + 24
    code: list[int] = []

    def put(a: int, b: int, c: int | None = None) -> None:
        code.extend((a, b, len(code) + 3 if c is None else c))

    for _ in range(lead):
        put(-1, byte, 0)
    put(-1, byte, 0)
    put(byte, state)
    put(load, load)
    put(state, load)
    put(state, state)
    put(0, state)
    put(one, count, leave)
    put(zero, zero, top)
    for _ in range(tail):
        put(-1, byte, 0)
    printed = leave + 3 * tail + 3
    put(state, printed)
    put(50, -1, 0)
    put(zero, zero, -1)
    code += [1, len(used), 48 - base - 3 * found.start, 0, 0]
    for *moves, answer in zip(*found.moves, found.answers, strict=True):
        code += [0 if to is None else base + 3 * to - 48 for to in moves]
        code.append(48 + bool(answer))
    return " ".join(map(str, code))


def subleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return subleq(request.table)


def subleq_balance_request(request: BalanceRequest) -> Program:
    """The squarer balanced layout of the default and the race without the fraction.

    The fraction is one token of about ``T/2`` bits, too wide to wrap: on its
    own it sets the square's side, so its balanced area grows as ``T**2``.
    """
    source = request.text_source()
    candidates = [source]
    if (other := subleq(request.table, fraction=False)) != source:
        candidates.append(other)
    return min(
        (balance_program(text, "subleq") for text in candidates), key=balance_score
    )
