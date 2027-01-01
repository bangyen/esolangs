"""S*bleq Boolean program generator: a stored table, a fraction, a sum or a loop.

The base stores a digit a row and moves the load's address by each input's
weight (:mod:`bit_lookup`).  Five routes race it: 32 rows a literal
under one loop that reads every input (:func:`_packed`; n=12 random 8,579 ->
1,591 chars), the whole table as one fraction ``p/q`` whose binary digits
the row's count of doublings brings to the sign (:func:`_fraction`; n=10
random 1847: 565 -> 462 chars, 2026-12-28), a sum of the inputs at weights
of either sign (:mod:`summed_reads`; n=12, ``a < b`` on six bits each: 312
chars), a count a class of interchangeable inputs, tested class by class
(n=12 palindromes: 281 chars), and, where at most 127 states answer, one
loop over the inputs (:func:`_walked`; two adjacent ones at n=12: 215
chars); those three measured 2026-12-31, the packed figure 2026-12-26.
Ignored inputs are read and dropped: the byte comes off a cell that starts
above every sum of the reads, so no read branches and none stores to ``-2``.

Readings (docs/limitations.md, a first implementation): the page leaves
open whether a ``-3`` instruction subtracts, stores or branches and what a
store to ``-2`` does, and names no stop of its own.  Every program answers
under each reading.  A ``-3`` instruction's jump target holds a negative
number, and so does the stop's after it, so the run stops right after the
print, branch or not, on a negative jump target: the stop of the Subleq
page the S*bleq page derives from ("jumping to this address (or any other
negative address) stops execution").  No program runs off the end of
memory.  The package's tests run every program under each reading.

Cell width (Decision): the fraction route's two literals hold up to about
``T`` bits each, about half that on random tables.  The page names no cell
width; the interpreter's cells are Python ints, unbounded, and its docstring
states it, so a generated program may lean on it (docs/limitations.md, a
first implementation).  Literals are written by :func:`format_integer`,
which has no decimal digit cap.

Size:
    O(T) text; n=10 random 1847: 462 chars, n=10 parity: 180 chars,
    n=10 and: 120 chars (3 cells an input, 4 a change of output by count
    after the first). Constants use 7n+9+d(49n+1)+3d(3n+6)+2d(3n) chars,
    ``d`` a number's digits, and n+2 commands; written bits 100 at n=8,
    683 at n=100 (2026-12-31).
"""

from collections.abc import Callable, Sequence

from esolangs.generation.bit_lookup import _Image, bit_lookup, read_runs
from esolangs.generation.helpers import _ASCII_ONE, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.packed_decoder import _sbleq_constant
from esolangs.generation.projection import input_weights, readings
from esolangs.generation.reflow import balance_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.summed_reads import sbleq_classed, sbleq_summed
from esolangs.generation.tape_walk import unbroken_walks
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer


def s_bleq(truth_table: str, *, fraction: bool = True) -> str:
    """Emit the shortest lookup, fraction, sum, count or loop; constants print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit)
    routes = [_walked(*walk, n) for walk in unbroken_walks(truth_table, n)]
    fractions = []
    for used in readings(truth_table, n):
        weights, kept = input_weights(truth_table, n, essential=used)
        routes.append(bit_lookup(weights, kept, direct=False))
        if len(kept) > 1 << _LOW:
            routes.append(_packed(weights, kept))
        if fraction and len(kept) > 1:
            fractions.append(_fraction(weights, kept))
    limit = min(map(len, routes))
    counted = sbleq_summed(truth_table, n, limit), sbleq_classed(truth_table, n)
    # A fraction wins only where strictly shorter: the others come first.
    return min([*routes, *filter(None, (*counted, *fractions))], key=len)


#: Low inputs a literal packs: 32 rows.
_LOW = 5


def _packed(weights: Sequence[int], table: str) -> str:
    """Return a lookup storing 32 rows a literal, all inputs read by one loop.

    ``row`` starts at 49; doubled, less the byte, an input, it ends at
    ``2**n + 48`` less the row.  Each 32 taken off steps the load to the next
    literal, until 0 to 31 below zero is left: the doublings that bring the
    row's bit to the top.  ``value`` is ``half - 1`` less the literal, so it is
    negative where the top bit is 1; doubled, a 1 loses ``2 * half`` and either
    way ``half - 1`` comes back.  A jump target is a cell, so the names used
    as targets are cells first.

    An ignored input is read and dropped; one between two essential ones ends
    the loop, whose exit then goes to a block that drops it and starts the loop
    again for the next run.
    """
    gaps, runs = read_runs(weights)
    size = 1 << _LOW
    half = 1 << (size - 1)
    image = _Image()
    at: dict[str, int] = {}

    def cells(**values: int | str) -> None:
        for name, value in values.items():
            at[name] = len(image.cells)
            image.emit(value)

    def put(a: int, b: str | int, c: str = "less", *, name: str = "") -> None:
        """Take cell ``b`` from ``a``; a result not positive jumps to ``c``."""
        if name:
            image.mark(name)
        image.emit(a, at.get(b, b) if isinstance(b, str) else b, at[c])

    # The first instruction jumps by the fifth cell, over the others.
    image.emit(3, 3, 4)
    cells(spare=0, read="drop", row=49, less=-1, value=half - 1, answer=48)
    cells(load="load", decode="decode", double="double", shift="shift", zero="zero")
    cells(add="add", again="again", show="show", divide="divide")
    cells(
        start="read" if gaps[0] else 0,
        inputs=1 - runs[0],
        size=size,
        one=half + 1,
        none=1 - half,
    )
    if gaps[0]:
        cells(clear="clear")
    drop = _dropper(cells, at, gaps)
    spare, row, value = at["spare"], at["row"], at["value"]

    image.mark("drop")
    image.emit(*drop * gaps[0])
    if gaps[0]:
        # The loop cannot start again at cell 0, which clears the spare.
        put(spare, "spare", "clear", name="read")
        image.mark("clear")
        put(spare, "row", "double")
    else:
        put(spare, "row", "double", name="read")
    put(row, "spare", name="double")
    put(row, -2)
    put(at["inputs"], "less", "start")
    if len(runs) > 1:
        # The exit's target is a cell in the block it goes to, which steps on a block.
        image.emit(spare, spare, len(image.cells) + 3)
        exit_ = len(image.cells)
        image.emit(exit_ + 1)
        for run in range(1, len(runs)):
            image.emit(*drop * gaps[run])
            here = len(image.cells)
            # The count left, 1, less the run is not positive: back to the loop.
            put(exit_, here + 6)
            put(at["inputs"], here + 7, "start")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*drop * gaps[-1])
    put(row, "size", "load", name="divide")
    image.uses.append((len(image.cells), "literal"))
    put(0, "less")
    put(spare, "spare", "divide")
    image.names["literal"] = len(image.cells) + 1
    put(value, "table", "decode", name="load")
    put(row, "less", "shift", name="decode")
    put(spare, "value", "show")
    put(at["answer"], "less")
    put(-3, "answer", name="show")
    put(spare, "spare", "less")
    put(spare, "value", "zero", name="shift")
    put(spare, "one", "add")
    put(spare, "none", "add", name="zero")
    put(value, "spare", "again", name="add")
    put(spare, "spare", "decode", name="again")
    image.store(table, size)
    return image.text()


def _dropper(
    cells: Callable[..., None], at: dict[str, int], gaps: Sequence[int]
) -> tuple[int, int, int]:
    """Return the instruction that reads an ignored input and drops it.

    It takes the byte off a cell placed here, above every sum of the reads,
    so it never branches; no store goes to ``-2``.
    """
    if sum(gaps):
        cells(big=_ASCII_ONE * sum(gaps) + 1)
    return at.get("big", 0), -2, 0


#: A 2x2 matrix ``(p, q, r, s)``, rows first.
type _Matrix = tuple[int, int, int, int]

#: Bits below which continued-fraction terms come one division at a time.
_SMALL = 64


def _times(m: _Matrix, n: _Matrix) -> _Matrix:
    """Return the matrix product ``m n``."""
    p, q, r, s = m
    t, u, v, w = n
    return p * t + q * v, p * u + q * w, r * t + s * v, r * u + s * w


def _undo(m: _Matrix, a: int, b: int, *, odd: bool) -> tuple[int, int]:
    """Return ``(x, y)`` with ``(a, b) = m (x, y)``; ``odd`` its determinant is -1."""
    p, q, r, s = m
    x, y = s * a - q * b, p * b - r * a
    return (-x, -y) if odd else (x, y)


def _half(a: int, b: int) -> tuple[list[int], _Matrix, int, int]:
    """Return the first terms of ``a/b``, ``a > b > 0``, to about half ``a``'s bits.

    The terms, ``m`` with ``(a, b) = m (x, y)``, and ``x > y > 0``.  The top
    half's terms come first, then those of what they leave, each from the
    leading bits alone.  Those may run past where the whole numbers' agree,
    and ``x > y > 0`` holds exactly while they do, so the last are taken back
    until it holds.
    """
    n = a.bit_length()
    terms: list[int] = []
    m: _Matrix = (1, 0, 0, 1)
    if n <= 2 * _SMALL:
        while 2 * b.bit_length() > n:
            q, r = divmod(a, b)
            if not r:
                break
            terms.append(q)
            m = (m[0] * q + m[1], m[0], m[2] * q + m[3], m[2])
            a, b = b, r
        return terms, m, a, b
    for second in (False, True):
        # The top half's terms leave about 3n/4 bits; the second take n/4 more.
        shift = n - a.bit_length() if second else n // 2
        if second and (not shift or 2 * (a.bit_length() - n + n // 2) <= _SMALL):
            break
        top, low = a >> shift, b >> shift
        if not top > low > 0:
            break
        found, step, _, _ = _half(top, low)
        x, y = _undo(step, a, b, odd=len(found) % 2 == 1)
        while found and not x > y > 0:
            q = found.pop()
            step = (step[1], step[0] - q * step[1], step[3], step[2] - q * step[3])
            x, y = q * x + y, x
        terms += found
        m = _times(m, step)
        a, b = x, y
    return terms, m, a, b


def _terms(a: int, b: int) -> list[int]:
    """Return every continued-fraction term of ``a/b``, ``a >= 0``, ``b > 0``."""
    terms: list[int] = []
    while b:
        if b.bit_length() > _SMALL and a > b and 2 * b.bit_length() > a.bit_length():
            found, _, x, y = _half(a, b)
            if found:
                terms += found
                a, b = x, y
                continue
        q, r = divmod(a, b)
        terms.append(q)
        a, b = b, r
    return terms


def _product(terms: list[int]) -> _Matrix:
    """Return the product of ``[[t, 1], [1, 0]]`` over ``terms``, halves first."""
    if len(terms) <= 8:
        m: _Matrix = (1, 0, 0, 1)
        for q in terms:
            m = (m[0] * q + m[1], m[0], m[2] * q + m[3], m[2])
        return m
    middle = len(terms) // 2
    return _times(_product(terms[:middle]), _product(terms[middle:]))


#: The parts of a table's interval whose simplest fractions are tried: the
#: whole, its two halves and its four quarters.  A fixed list, not a search.
_SPLITS = (1, 2, 4)


def _simplest(a: int, b: int, c: int, d: int) -> tuple[int, int]:
    """Return the simplest fraction ``(p, q)`` in the open interval ``(a/b, c/d)``.

    By continued fractions, ``0 <= a/b < c/d``: the terms both ends share,
    all but the last of the shorter, are the fraction's; then whole parts and
    reciprocals as long as both ends share them.  A rule, not a scan over
    denominators.
    """
    low, high = _terms(a, b), _terms(c, d)
    shared = 0
    last = min(len(low), len(high)) - 1
    while shared < last and low[shared] == high[shared]:
        shared += 1
    m = _product(low[:shared])
    odd = shared % 2 == 1
    a, b = _undo(m, a, b, odd=odd)
    c, d = _undo(m, c, d, odd=odd)
    if odd:
        a, b, c, d = c, d, a, b
    m00, m01, m10, m11 = m
    while True:
        whole = a // b
        if (whole + 1) * d < c:
            top, bottom = whole + 1, 1
            break
        if a == whole * b:
            k = d // (c - whole * d) + 1
            top, bottom = whole * k + 1, k
            break
        m00, m01 = m00 * whole + m01, m00
        m10, m11 = m10 * whole + m11, m10
        a, b, c, d = d, c - whole * d, b, a - whole * b
    return m00 * top + m01 * bottom, m10 * top + m11 * bottom


def _fractions(bits: int, size: int) -> list[tuple[int, int]]:
    """Return the fractions in ``[bits / 2**size, (bits + 1) / 2**size)`` tried.

    0 where it is in the interval, then the simplest of each part
    ``_SPLITS`` cuts it into.
    """
    found = [(0, 1)] if bits == 0 else []
    for parts in _SPLITS:
        low, den = bits * parts, parts << size
        found.extend(
            _simplest(low + part, den, low + part + 1, den) for part in range(parts)
        )
    return found


def _fraction(weights: Sequence[int], table: str) -> str | None:
    """Return the table as one fraction, decoded by doubling, the shortest tried.

    The row number is read as :func:`_packed` reads it, so ``row`` ends at
    ``2**n + 48`` less the row; that many doublings of ``x = p/q`` mod 1,
    the doubling map on ``value = (2x - 1) q``, bring a digit to the sign.
    Row ``T - 1 - k`` reads digit ``k`` of ``2**48 x`` mod 1, so ``p`` is
    the fraction's ``a`` times ``2**-48`` mod ``q``, which wants an odd
    ``q``; a negative value prints 1, so the digits are the rows' answers
    negated.  Where the simplest fraction's ``q`` is even, a part's may be
    odd, and the shortest program wins.
    """
    gaps, runs = read_runs(weights)
    size = len(table)
    bits = int("".join("10"[int(table[size - 1 - k])] for k in range(size)), 2)
    best: str | None = None
    for a, q in _fractions(bits, size):
        if q % 2:
            p = a * pow(2, -48, q) % q
            source = _fraction_text(gaps, runs, 2 * p - q, q)
            if best is None or len(source) < len(best):
                best = source
    return best


def _fraction_text(gaps: list[int], runs: list[int], value: int, q: int) -> str:
    """Return the fraction's program: the reads, then doublings to the row's digit.

    ``none`` is 0 through the reads, so it is the loop's back-jump cell
    where no input is ignored first, then ``-q``.  ``inputs`` ends at 1,
    the decrement of ``row`` a doubling.  A doubling takes ``value`` to
    ``2 value - q`` or ``2 value + q`` by its sign, which keeps it in
    ``[-q, q)``; ``row`` not positive, the sign prints.
    """
    image = _Image()
    at: dict[str, int] = {}

    def cells(**values: int | str) -> None:
        for name, cell in values.items():
            at[name] = len(image.cells)
            image.emit(cell)

    def put(a: int, b: str | int, c: str = "less", *, name: str = "") -> None:
        """Take cell ``b`` from ``a``; a result not positive jumps to ``c``."""
        if name:
            image.mark(name)
        image.emit(a, at.get(b, b) if isinstance(b, str) else b, at[c])

    image.emit(3, 3, 4)
    cells(spare=0, read="drop", row=49, less=-1, value=value, answer=48)
    cells(inputs=1 - runs[0], none=0, one=q)
    cells(double="double", decode="decode", zero="zero", add="add", again="again")
    cells(test="test", show="show")
    if gaps[0]:
        cells(start="read", clear="clear")
    else:
        # 0 until negated after the reads: the loop starts again at cell 0.
        at["start"] = at["none"]
    drop = _dropper(cells, at, gaps)
    spare, row = at["spare"], at["row"]

    image.mark("drop")
    image.emit(*drop * gaps[0])
    if gaps[0]:
        put(spare, "spare", "clear", name="read")
        image.mark("clear")
        put(spare, "row", "double")
    else:
        put(spare, "row", "double", name="read")
    put(row, "spare", name="double")
    put(row, -2)
    put(at["inputs"], "less", "start")
    if len(runs) > 1:
        image.emit(spare, spare, len(image.cells) + 3)
        exit_ = len(image.cells)
        image.emit(exit_ + 1)
        for run in range(1, len(runs)):
            image.emit(*drop * gaps[run])
            here = len(image.cells)
            put(exit_, here + 6)
            put(at["inputs"], here + 7, "start")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*drop * gaps[-1])
    put(at["none"], "one", "again")
    put(row, "inputs", "test", name="decode")
    put(spare, "value", "zero")
    put(spare, "one", "add")
    put(spare, "none", "add", name="zero")
    put(at["value"], "spare", "again", name="add")
    put(spare, "spare", "decode", name="again")
    put(spare, "value", "show", name="test")
    put(at["answer"], "less")
    put(-3, "answer", name="show")
    put(spare, "spare", "less")
    for cell, name in image.uses:
        image.cells[cell] = image.names[name]
    return " ".join(map(format_integer, image.cells))


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Return one loop moving a state machine through a table of addresses.

    A state is three cells: its two moves, each 48 less the next state's
    address, and its answer.  The state is held less 48, so adding the byte
    read gives the move's address, written into the load's own operand.  A
    jump target is a cell, so each is the address of the following
    instruction, or unused where the result is positive.
    """
    lead, tail = min(used), n - 1 - max(used)
    # Eleven instructions of loop, two an ignored input, five to answer.
    size = 3 * (11 + 2 * (lead + tail) + 5)
    one, count, state, spare, byte, zero, top, leave, halt = range(size, size + 9)
    code: list[int] = []
    targets: list[int] = []

    def put(a: int, b: int, c: int | None = None) -> None:
        """Add an instruction; ``c`` None falls through or jumps on."""
        if c is None:
            c = size + 9 + len(targets)
            targets.append(len(code) + 3)
        code.extend((a, b, c))

    def drop(times: int) -> None:
        for _ in range(times):
            put(byte, byte)
            put(byte, -2)

    drop(lead)
    start = len(code)
    load = start + 8 * 3 + 1
    put(byte, byte)
    put(byte, -2)
    put(state, byte, 0)
    put(load, load)
    put(spare, spare)
    put(spare, state)
    put(load, spare, 0)
    put(state, state)
    put(state, 0, 0)
    put(count, one, leave)
    put(zero, zero, top)
    after = len(code)
    drop(tail)
    printed = len(code) + 3 * 3 + 1
    put(spare, spare)
    put(spare, state)
    put(printed, spare, 0)
    # A held -1 is the print's target and the stop's: it stops after, branch or not.
    put(-3, 50, halt)
    put(zero, zero, halt)
    # The table starts past 48, so a held state stays positive.
    base = max(49, size + 9 + len(targets))
    held = [1, len(used), base + 3 * found.start - 48, 0, 0, 0]
    data = [*held, start, after, -1, *targets]
    data += [0] * (base - size - len(data))
    for *moves, answer in zip(*found.moves, found.answers, strict=True):
        data += [0 if to is None else 48 - base - 3 * to for to in moves]
        data.append(48 + bool(answer))
    assert len(code) == size
    return " ".join(map(str, code + data))


def s_bleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return s_bleq(request.table)


def s_bleq_balance_request(request: BalanceRequest) -> Program:
    """Return the squarest layout of the default or the race without a fraction.

    A fraction's literal, up to ``T`` bits, is one token wider than the
    square's side, so its balanced area grows as ``T**2`` (T**2.00 from n=10
    to 12, 2026-12-28).
    """
    candidates = request.text_source(), s_bleq(request.table, fraction=False)
    return min(
        (balance_program(text, "s_bleq") for text in candidates), key=balance_score
    )
