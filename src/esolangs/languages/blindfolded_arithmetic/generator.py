"""Blindfolded Arithmetic Boolean program generator: shift the table by the row.

Straight-line code, run once, or a walk.  ``b`` is built as the integer whose bit ``r``
is row ``r``'s answer in the table read at the essential inputs, from the top
down: ``b`` shifts left by one (``b=b+b``) or by a register holding a power of
two, and registers are added or subtracted between shifts.  They hold 1, 2, 4
and 8, or 5, 16, 25 and 64, whichever is shorter.  The
input ``i`` is the row plus one, so ``i - 1`` is the row; each essential bit,
least significant first, divides ``b`` by ``1 + bit * (Q - 1)`` for
``Q = 2**2**m``, keeping Q-1 by squaring, and an ignored bit is dropped unused.
The ignored bits below the first essential one go at once, by d and e's
leftover powers of two (n=8 x1 149 -> 125 chars).
Neighbouring inputs the table cannot tell apart share one Q, so a run of g
is a digit of g + 1 rows and a symmetric table has n + 1 (n=10 parity 3,257
-> 407 chars).  Such inputs apart, or in small runs, instead divide by
``1 + bit`` squared up to their weight, a count a class
([ablations.class_weights]).  A negative weight divides on a 0.
Where the trailing inputs, the row's low bits, leave two tables, a first
lookup finds which and its counter is left holding the leading bits: twice
that plus the bit found plus one is the second lookup's ``i``.
A rest that splits again takes another.
``i`` becomes ``b``'s low bit, and ``e = e / e`` on a zeroed ``e`` halts and
prints it.  A constant run of 32 or more rows is D shifts by the largest
register, done as one by its D-th power, squaring it and restoring it.

A table few states answer may instead rerun the program once an input, each run
taking the state to a remainder of one integer
(:mod:`esolangs.languages.blindfolded_arithmetic.walk`; n=10 parity 407 -> 227
chars, [ablations.state_machine]).

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

Size:
    Theta(T) text, 8 or 9 instructions an essential input (5 to 7 inside
    a run) and one an ignored one; constants use 11 chars and two commands
    (workspace <= n+8 bits).
    n=4 parity: 197 chars, n=10 parity: 227 chars.  A leading constant
    half or quarter is free (the mirror puts it on top); a middle one quarter
    at n=16 takes 134,609 chars and a dense table 179,099.

Decisions:
    Shifting by 1, 4 or 6 rows wherever that is cheapest takes 0.44
    instructions a row on random tables; fixed radix-32 digits took 0.55
    ([ablations.free_shifts]).  1, 2, 4 and 8 need five instructions less of
    setup and restore, and win on small or sparse tables.

    The shorter of the table and its complement is built, the complement's
    answer negated by ``i = a - i``: historical or at n=10
    8,849 -> 677 chars (2026-10-28)
    ([ablations.complement_table]).

    The reversed table read with negated inputs (divisor ``Q - bit * (Q - 1)``,
    same cost) is also tried: historical and at n=8 1,061 -> 551
    (2026-10-28; [ablations.mirror_lookup]).

    Counter and quotient alternate registers while ``c`` stays 2 and ``e``
    holds Q-1: (Q-1)(Q+1) updates it without a saved copy. The counter
    copies disappear ([ablations.alternating_counter_rounds_trick]).
"""

from collections.abc import Callable, Sequence
from functools import cache, partial
from typing import Literal, NamedTuple

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    background_prefixes,
    counted_lookup,
    essential_inputs,
    input_weights,
    interchangeable_runs,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.blindfolded_arithmetic.walk import walked
from esolangs.runtime._program import Program

type _Name = Literal["octal", "mixed"]


class _Base(NamedTuple):
    """Four registers of constants that the table's integer is built from."""

    #: Code setting ``registers``, then code leaving a = 1 and c = 2 again.
    setup: tuple[str, ...]
    finish: tuple[str, ...]
    registers: dict[int, str]
    #: Code resetting the largest register, a power of two, after squaring it.
    restore: tuple[str, ...]
    #: Largest carry between windows, either sign.
    carry: int


_OCTAL = _Base(
    ("a=i/i", "c=a+a", "d=c+c", "e=d+d"),
    (),
    {1: "a", 2: "c", 4: "d", 8: "e"},
    ("e=d+d",),
    1,
)
#: log2 of the d and e each base leaves, free until the lookup's ``e=a*a``.
_POWERS = {"octal": (2, 3), "mixed": (6, 4)}
_NAMES: tuple[_Name, ...] = ("octal", "mixed")
#: Of the 12,936 register sets a seven-instruction setup reaches below 131,
#: the one building random tables in the fewest instructions at n=7..12
#: ([ablations.free_shifts]).
_MIXED = _Base(
    ("a=i/i", "c=a+a", "d=c+c", "a=a+d", "e=d*d", "d=d*e", "c=a*a"),
    ("a=i/i", "c=a+a"),
    {5: "a", 16: "e", 25: "c", 64: "d"},
    ("d=a*e", "d=d-e"),
    2,
)


class _Windows(NamedTuple):
    """How a base reads bits off the low end of the integer."""

    #: The fewest signed registers summing to each value.
    sums: dict[int, tuple[str, ...]]
    #: Per width, the instruction shifting by it.
    shifts: dict[int, str]
    #: Per width and value of the low bits plus carry in: (carry out, cost).
    moves: dict[int, dict[int, list[tuple[int, int]]]]


def _terms(count: int, register: str) -> list[str]:
    """Return ``count`` signed copies of ``register``."""
    return [f"b=b{'+' if count > 0 else '-'}{register}"] * abs(count)


def _octal_sum(value: int) -> tuple[str, ...]:
    """Spell ``value`` in 8s, then a rest of -2..5 in at most two of 1, 2, 4.

    As few terms as any signed sum of 1, 2, 4 and 8 for ``|value| <= 16``.
    """
    sign = 1 if value >= 0 else -1
    eights = (abs(value) + 2) // 8
    rest = {
        -2: (0, -1, 0),
        -1: (-1, 0, 0),
        0: (0, 0, 0),
        1: (1, 0, 0),
        2: (0, 1, 0),
        3: (-1, 0, 1),
        4: (0, 0, 1),
        5: (1, 0, 1),
    }
    ones, twos, fours = rest[abs(value) - 8 * eights]
    return tuple(
        _terms(sign * eights, "e")
        + _terms(sign * fours, "d")
        + _terms(sign * twos, "c")
        + _terms(sign * ones, "a")
    )


def _mixed_sum(value: int) -> tuple[str, ...]:
    """Spell ``value`` as 16s, 25s and 5s: 16 is 1 mod 5, so -2..2 16s leave 5s.

    The 5s go as the nearest 25s and the rest; 64 is unused.  Up to 8
    terms more than the fewest (random tables 0.5-3.7% longer at n = 8, 10).
    """
    sixteens = (value + 2) % 5 - 2
    fives = (value - 16 * sixteens) // 5
    sign = 1 if fives >= 0 else -1
    twentyfives = sign * ((abs(fives) + 2) // 5)
    return tuple(
        _terms(twentyfives, "c")
        + _terms(sixteens, "e")
        + _terms(fives - 5 * twentyfives, "a")
    )


@cache
def _windows(name: _Name) -> _Windows:
    """Tabulate the base ``name``'s windows: O(1) for a base."""
    base = {"octal": _OCTAL, "mixed": _MIXED}[name]
    limit = (base.carry + 1) * max(base.registers)
    spell = {"octal": _octal_sum, "mixed": _mixed_sum}[name]
    sums = {value: spell(value) for value in range(-limit, limit + 1)}
    shifts = {1: "b=b+b"} | {
        size.bit_length() - 1: f"b=b*{register}"
        for size, register in base.registers.items()
        if size > 2 and size & (size - 1) == 0
    }
    carries = range(-base.carry, base.carry + 1)
    moves = {
        width: {
            low: [
                (carry, 1 + len(sums[low - (carry << width)]))
                for carry in carries
                if low - (carry << width) in sums
            ]
            for low in range(-base.carry, (1 << width) + base.carry)
        }
        for width in shifts
    }
    return _Windows(sums, shifts, moves)


@cache
def _choices(name: _Name) -> list[list[list[tuple[int, int, int, int]]]]:
    """List each window's moves by carry: width, carry's place, price, carry."""
    base = {"octal": _OCTAL, "mixed": _MIXED}[name]
    _, shifts, moves = _windows(name)
    return [
        [
            [
                (width, out + base.carry, price, out)
                for width in shifts
                for out, price in moves[width][(window & ((1 << width) - 1)) + carry]
            ]
            for carry in range(-base.carry, base.carry + 1)
        ]
        for window in range(1 << max(shifts))
    ]


#: Shortest constant run tried as a power of the largest register.
_LEAST_RUN = 32


def _shift(base: _Base, digits: int) -> list[str]:
    """Multiply ``b`` by the largest register to the ``digits``, by squaring."""
    radix = base.registers[max(base.registers)]
    code = []
    for place in range(digits.bit_length()):
        if digits >> place & 1:
            code.append(f"b=b*{radix}")
        if place < digits.bit_length() - 1:
            code.append(f"{radix}={radix}*{radix}")
    return [*code, *base.restore] if digits > 1 else code


def _table_integer(truth_table: str, name: _Name) -> list[str]:
    """Return the code leaving ``b`` = the table, bit ``r`` = row ``r``.

    ``i`` is untouched; ``a`` and ``c`` hold 1 and 2 on exit.  The bits are
    cut into windows, each as wide as some shift and holding the bits plus a
    carry in, less its own carry out, as signed registers.  One pass from
    the high end keeps the cheapest cut for each carry into a position.
    """
    base = {"octal": _OCTAL, "mixed": _MIXED}[name]
    sums, shifts, _ = _windows(name)
    choices = _choices(name)
    widest = max(shifts)
    rows = truth_table.rstrip("0")
    size = len(rows)
    window = 0
    windows = [0] * (size + widest)
    for at in range(size - 1, -1, -1):
        window = (window << 1 | (rows[at] == "1")) & ((1 << widest) - 1)
        windows[at] = window
    carries = range(-base.carry, base.carry + 1)
    # A long constant run carries its own bit up, so it is one shift by a
    # power of the largest register, entered at any offset within a digit.
    runs = {
        start + offset: (int(bit), (stop - start - offset) // widest)
        for start, stop, bit in constant_spans(truth_table, _LEAST_RUN)
        if stop <= size
        for offset in range(widest)
    }
    # cost[p][c], and the choice made: a width and carry out, or None where
    # the rest of the integer is itself a sum of registers.
    far = 1 << 60
    cost = [[far] * len(carries) for _ in range(size + widest)]
    back: list[list[tuple[int, int] | None]] = [[None] * len(carries) for _ in cost]
    for at in range(size + widest - 1, -1, -1):
        for carry in carries:
            best, choice = far, None
            if size - at <= widest and (rest := windows[at] + carry) in sums:
                best = len(sums[rest])
            if at < size:
                for width, place, price, out in choices[windows[at]][
                    carry + base.carry
                ]:
                    if (total := cost[at + width][place] + price) < best:
                        best, choice = total, (width, out)
            bit, digits = runs.get(at, (far, 0))
            if bit == carry:
                total = cost[at + digits * widest][carry + base.carry]
                total += len(_shift(base, digits))
                if total < best:
                    best, choice = total, (digits * widest, carry)
            cost[at][carry + base.carry] = best
            back[at][carry + base.carry] = choice
    steps: list[tuple[str, ...]] = []
    at = carry = 0
    while (step := back[at][carry + base.carry]) is not None:
        width, out = step
        if width in shifts:
            value = (windows[at] & ((1 << width) - 1)) + carry
            terms = sums[value - (out << width)]
            steps.append((shifts[width], *terms))
        else:
            steps.append(tuple(_shift(base, width // widest)))
        at, carry = at + width, out
    steps.append(sums[windows[at] + carry])
    return [
        *base.setup,
        *(code for step in reversed(steps) for code in step),
        *base.finish,
    ]


@cache
def _drop(bits: int, powers: tuple[int, int]) -> tuple[str, ...]:
    """Return the fewest instructions dividing ``i`` by ``2**bits``.

    ``c`` = 2 stays; ``d`` and ``e`` start at ``2**powers`` and may be
    multiplied together.  Breadth first over (d, e, bits left): O(bits^3).
    """
    start = (*powers, bits)
    back: dict[tuple[int, int, int], tuple[tuple[int, int, int], str] | None] = {
        start: None
    }
    queue = [start]
    for state in queue:
        d, e, left = state
        if left == 0:
            code: list[str] = []
            at = state
            while (step := back[at]) is not None:
                at, line = step
                code.append(line)
            return tuple(reversed(code))
        logs = {"c": 1, "d": d, "e": e}
        moves = [
            ((d, e, left - log), f"i=i/{r}") for r, log in logs.items() if log <= left
        ]
        moves += [
            ((logs["d"] + logs[r], e, left), f"d=d*{r}")
            for r in logs
            if logs["d"] + logs[r] <= bits
        ]
        moves += [
            ((d, logs["e"] + logs[r], left), f"e=e*{r}")
            for r in logs
            if logs["e"] + logs[r] <= bits
        ]
        for nxt, line in moves:
            if nxt not in back:
                back[nxt] = (state, line)
                queue.append(nxt)
    raise AssertionError(bits)


def _raise(free: str, power: int) -> list[str]:
    """Return the code taking ``e`` from Q - 1 to ``Q**power - 1``.

    A power of two squares by (Q - 1)(Q + 1), two instructions a doubling;
    any other multiplies Q up in place, ``power`` + 2.
    """
    if power & (power - 1) == 0:
        return [f"{free}=e+c", f"e=e*{free}"] * (power.bit_length() - 1)
    return [f"{free}=e+a", "e=e+a", *["e=e*" + free] * (power - 1), "e=e-a"]


def _lookup(
    n: int,
    essential: list[int],
    *,
    flips: int = 0,
    powers: tuple[int, int] = (0, 0),
    runs: tuple[int, ...] = (),
) -> tuple[list[str], str]:
    """Return the code shifting ``b`` right by the essential bits of ``i - 1``.

    With it comes the register left holding the bits above those.

    ``c`` must start at 2 and stays there; ``e`` holds Q-1 and squares by (Q-1)(Q+1).
    The counter alternates with its quotient scratch, removing copies.
    An ignored input's bit is dropped from the counter unused; rounds stop at the
    most significant essential input.  Every divisor is 2 or
    ``1 + bit * (Q - 1)``, never 0, until the halt. A bit in ``flips``
    uses ``Q - bit * (Q - 1)`` for that input.  The ignored bits below the
    first essential one go together before ``e=a*a``, dividing by the base's
    leftover powers of two in d and e (``powers``, their log2).

    ``runs`` groups the essential inputs from the least significant: a run's
    inputs all divide by the same Q, which then rises to its power
    ``len + 1``.  Empty means every input alone.  The first run's Q is 2,
    whose divisor ``1 + bit`` (``2 - bit`` flipped) needs no multiply.
    """
    low = n - 1 - essential[-1] if essential else 0
    first = runs[0] if runs else 1
    # e is Q - 1; the first run never reads it.
    code = ["i=i-a", *_drop(low, powers)]
    if first < len(essential):
        code.append("e=a*a")
    counter, scratch = "i", "d"
    # Each essential input's place in its run, and the run's length at its end.
    ends = [0] * len(essential)
    at = 0
    for length in runs or (1,) * len(essential):
        at += length
        ends[at - 1] = length
    seen = 0
    for k in range(n - 1 - low, (essential or [n])[0] - 1, -1):
        if k not in essential:
            code.append(f"{counter}={counter}/c")
            continue
        code += [
            f"{scratch}={counter}/c",
            f"{counter}={counter}-{scratch}",
            f"{counter}={counter}-{scratch}",
        ]
        flipped = flips & (1 << (n - 1 - k))
        if seen < first:
            # Q is 2: e is still 1.
            code.append(
                f"{counter}=c-{counter}" if flipped else f"{counter}={counter}+a"
            )
        else:
            code.append(f"{counter}={counter}*e")
            if flipped:
                code.append(f"{counter}=e-{counter}")
            code.append(f"{counter}={counter}+a")
        code.append(f"b=b/{counter}")
        length = ends[seen]
        seen += 1
        if length and seen < len(essential):
            code += _raise(counter, length + 1)
        counter, scratch = scratch, counter
    # A retained divisor Q means b was divided by Q already; otherwise it
    # is only 1. Its overlap with the even table copy stays within 2T bits.
    return code, counter


def _weighted(
    weights: Sequence[int], *, flip: bool, powers: tuple[int, int]
) -> tuple[list[str], str]:
    """Return the code shifting ``b`` right by each input bit's weight.

    With it comes the register left holding the bits above those.

    A bit's divisor starts at ``1 + bit`` and squares to ``1`` or ``2^(2^j)``,
    so a weight costs a square a place and a division a set place, whatever
    order the classes come in.  A negative weight's bit counts
    clear; ``flip`` turns every bit over.
    """
    low = next(k for k, weight in enumerate(reversed(weights)) if weight)
    code = ["i=i-a", *_drop(low, powers)]
    counter, scratch = "i", "d"
    first = next(k for k, weight in enumerate(weights) if weight)
    for weight in reversed(weights[first : len(weights) - low]):
        if not weight:
            code.append(f"{counter}={counter}/c")
            continue
        clear = flip != (weight < 0)
        code += [
            f"{scratch}={counter}/c",
            f"{counter}={counter}-{scratch}",
            f"{counter}={counter}-{scratch}",
            f"{counter}=c-{counter}" if clear else f"{counter}={counter}+a",
        ]
        for place, bit in enumerate(f"{abs(weight):b}"[::-1]):
            if place:
                code.append(f"{counter}={counter}*{counter}")
            if bit == "1":
                code.append(f"b=b/{counter}")
        counter, scratch = scratch, counter
    return code, counter


def _counted(projected: str, runs: tuple[int, ...]) -> str:
    """Return the table indexed by each run's count of ones, mixed radix.

    The least significant run is the lowest digit; a run of g has g + 1 values.
    """
    weights = []
    span = 1
    for length in runs:
        weights += [span] * length
        span *= length + 1
    table = [projected[0]] * span
    at = [0] * len(projected)
    for row in range(1, len(projected)):
        low = row & -row
        at[row] = at[row ^ low] + weights[low.bit_length() - 1]
        table[at[row]] = projected[row]
    return "".join(table)


def blindfolded_arithmetic(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for input ``row + 1``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "i=i-i;i=i/a" if bit == "0" else "i=i/i;i=i/a"
    best = _shortest(truth_table, n)
    # The counter gives up the low bits first: split the inputs last to first.
    order = _reversed(truth_table, n)
    for tables in split_chains(order, n):
        best = min(best, _split(tables), key=len)
    code = ";".join(best)
    walk = walked(
        truth_table,
        n,
        {_POWERS[name]: partial(_table_integer, name=name) for name in _NAMES},
    )
    return code if walk is None else min(code, walk, key=len)


def _reversed(table: str, n: int) -> str:
    """Return ``table`` with its inputs in the opposite order."""
    rows = [0]
    for k in range(n):
        rows += [row | 1 << (n - 1 - k) for row in rows]
    return "".join(table[row] for row in rows)


def _split(tables: Sequence[str]) -> list[str]:
    """Look up each table in turn, their inputs all running from the last back."""
    sizes = [len(table).bit_length() - 1 for table in tables]
    code: list[str] = []
    for at, (table, m) in enumerate(zip(tables, sizes, strict=True), 1):
        held = sum(sizes[at:]) - len(sizes[at:])
        code += _shortest(_reversed(table, m), m, held=held)
    return code


def _finish(code: list[str], counter: str, *, flip: bool, held: bool) -> list[str]:
    """Print ``b``'s low bit, or its complement; ``held`` makes it a row's last."""
    if not held:
        tail = ["i=a-i"] if flip else []
        return [*code, "e=b/c", "e=e*c", "i=b-e", *tail, "e=e-e", "e=e/e"]
    tail = ["b=a-b"] if flip else []
    return [
        *code,
        "e=b/c",
        "e=e*c",
        "b=b-e",
        *tail,
        f"i={counter}+{counter}",
        "i=i+b",
        "i=i+a",
        "b=b-b",
    ]


def _shortest(truth_table: str, n: int, *, held: int = 0) -> list[str]:
    """Return the shortest single lookup of a table that varies.

    ``held`` inputs come before the table's own: the row they make is doubled
    and the answer added to it.
    """
    essential = essential_inputs(truth_table, n)
    projected = read_at(truth_table, essential, n)
    # A set bit costs an instruction: the complement or reversal may be shorter.
    candidates: list[list[str]] = []
    integer = cache(_table_integer)  # Lookups share tables.

    def add(table: str, lookup: Callable[..., tuple[list[str], str]]) -> None:
        for flip in (False, True):
            bits = table.translate(str.maketrans("01", "10")) if flip else table
            for base in _NAMES:
                shift, counter = lookup(powers=_POWERS[base])
                code = integer(bits, base) + shift
                candidates.append(_finish(code, counter, flip=flip, held=held > 0))

    prefix = background_prefixes(projected) if len(projected) >= 256 else ()
    masks = dict.fromkeys((0, len(projected) - 1, *(mask for mask, _ in prefix)))
    for mask in masks:
        table = "".join(projected[row ^ mask] for row in range(len(projected)))
        flips = sum(
            1 << (n - 1 - k)
            for i, k in enumerate(reversed(essential))
            if mask & (1 << i)
        )
        add(table, partial(_lookup, n, essential, flips=flips))
    runs = interchangeable_runs(projected)
    if max(runs) > 1:
        counts = _counted(projected, runs)
        every = sum(1 << (n - 1 - k) for k in essential)
        for read, flips in ((counts, 0), (counts[::-1], every)):
            add(read, partial(_lookup, n, essential, flips=flips, runs=runs))
    weighted = input_weights(truth_table, n)
    lookups = signed_lookups(weighted)
    if (classed := counted_lookup(weighted)) is not None:
        lookups.append(classed)
    for summed in lookups:
        for read, mirror in ((summed.table, False), (summed.table[::-1], True)):
            add(read, partial(_weighted, summed.weights, flip=mirror))
    return min(candidates, key=len)


def blindfolded_arithmetic_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return blindfolded_arithmetic(request.table)
