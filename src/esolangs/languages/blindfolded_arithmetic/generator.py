"""Blindfolded Arithmetic Boolean program generator: shift the table by the row.

Straight-line code, run once.  ``b`` is built as the integer whose bit ``r``
is row ``r``'s answer in the table read at the essential inputs, by Horner's
rule in base 8 with the digit summed from registers holding 1, 2, 4 and 8, or
in base 32 from 2, 8, 13 and 32, whichever is shorter.  The
input ``i`` is the row plus one, so ``i - 1`` is the row; each essential bit,
least significant first, divides ``b`` by ``1 + bit * (Q - 1)`` for
``Q = 2**2**m``, keeping Q-1 by squaring, and an ignored bit is dropped unused.
``i`` becomes ``b``'s low bit, and ``e = e / e`` on a zeroed ``e`` halts and
prints it.  A constant run of 32 or more rows leaves D digits empty; its D
shifts become one by the radix to the D, squaring its register and
restoring it.

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

Size:
    Theta(T) text, 8 or 9 instructions an essential input and one an
    ignored one; constants use 11 chars and two commands (workspace <= n+8 bits).
    n=4 parity: 311 chars, n=10 parity: 4,037 chars.  A leading constant
    half or quarter is free (the mirror puts it on top); a middle one quarter
    at n=16 takes 163,475 chars against 183,017 unfolded.

Decisions:
    Base 32 pays four more instructions of setup for 0.55 a row against 0.67
    ([ablations.radix_32_digits]); it is the shorter from about n = 6.

    Each digit is added as ``v`` or as ``v`` less the radix with a carry up,
    whichever totals fewer signed registers
    ([ablations.signed_digits]).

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

from functools import cache
from typing import NamedTuple

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.wrap import wrap_tokens
from esolangs.runtime._program import Program

#: One instruction and its separator; a break after ``;`` is whitespace.
_INSTRUCTION = r"[^;]*;?"


class _Base(NamedTuple):
    """A radix 2**width and the registers its Horner digits are summed from."""

    width: int
    #: Code setting ``registers``, then code leaving a = 1 and c = 2 again.
    setup: tuple[str, ...]
    finish: tuple[str, ...]
    registers: dict[int, str]
    #: Code resetting the radix register after it was squared.
    restore: tuple[str, ...]


_OCTAL = _Base(
    3,
    ("a=i/i", "c=a+a", "d=c+c", "e=d+d"),
    (),
    {1: "a", 2: "c", 4: "d", 8: "e"},
    ("e=d+d",),
)
#: Of every register triple a seven-instruction setup reaches in radix 16, 32
#: or 64, these sum random digits in the fewest instructions at n=7..10
#: ([ablations.radix_32_digits]).
_RADIX_32 = _Base(
    5,
    ("a=i/i", "c=a+a", "d=c+c", "a=a+d", "e=c*d", "a=a+e", "d=d*e"),
    ("a=i/i",),
    {2: "c", 8: "e", 13: "a", 32: "d"},
    ("d=c*e", "d=c*d"),
)


@cache
def _terms(width: int) -> dict[int, tuple[str, ...]]:
    """Return the fewest signed registers summing to each digit, carry included.

    Breadth first over sums within twice the radix, so O(1) for a radix.
    """
    registers = (_OCTAL if width == _OCTAL.width else _RADIX_32).registers
    limit = 2 << width
    sums: dict[int, tuple[str, ...]] = {0: ()}
    queue = [0]
    for value in queue:
        for size, name in registers.items():
            for total, term in ((value + size, f"+{name}"), (value - size, f"-{name}")):
                if abs(total) <= limit and total not in sums:
                    sums[total] = (*sums[value], term)
                    queue.append(total)
    return sums


#: Shortest constant run tried as a power: 32 rows are ten ``b=b*e``.
_LEAST_RUN = 32


def _shift(base: _Base, digits: int) -> list[str]:
    """Multiply ``b`` by the radix to the ``digits``, squaring its register."""
    radix = base.registers[1 << base.width]
    code = []
    for place in range(digits.bit_length()):
        if digits >> place & 1:
            code.append(f"b=b*{radix}")
        if place < digits.bit_length() - 1:
            code.append(f"{radix}={radix}*{radix}")
    return [*code, *base.restore] if digits > 1 else code


def _table_integer(truth_table: str, base: _Base = _OCTAL) -> list[str]:
    """Return the code leaving ``b`` = the table, bit ``r`` = row ``r``.

    ``i`` is untouched; ``a`` and ``c`` hold 1 and 2 on exit.  Each digit
    ``v`` (plus the carry in) is added as ``v`` or as ``v`` less the radix,
    carrying one up, whichever the cheaper rounds out over the whole table:
    two states, one pass.
    """
    width, radix = base.width, 1 << base.width
    sums = _terms(width)
    value = int(truth_table[::-1], 2)
    bits = format(value, "b")[::-1]
    digits = [int(bits[k : k + width][::-1], 2) for k in range(0, len(bits), width)]
    # Backpointers preserve the signed-digit tie order without copying every
    # prefix at each digit: two states per digit, O(T) total construction.
    best = {0: 0}
    layers: list[dict[int, tuple[int, tuple[str, ...]]]] = []
    for digit in [*digits, 0]:
        costs: dict[int, int] = {}
        layer: dict[int, tuple[int, tuple[str, ...]]] = {}
        for carry, cost in best.items():
            for total, out in ((digit + carry, 0), (digit + carry - radix, 1)):
                terms = sums[total]
                if out not in costs or cost + len(terms) < costs[out]:
                    costs[out] = cost + len(terms)
                    layer[out] = (carry, terms)
        best = costs
        layers.append(layer)
    plan = []
    carry = 0
    for layer in reversed(layers):
        carry, terms = layer[carry]
        plan.append(terms)
    plan.reverse()
    while plan and not plan[-1]:
        plan.pop()
    # A constant run of rows leaves its whole digits empty (a one run by
    # carrying): their shifts become one shift by a power of the radix.
    runs = {}
    for start, stop, _ in constant_spans(truth_table, _LEAST_RUN):
        low, high = -(-start // width), min(stop // width, len(plan) - 1)
        if not any(plan[low:high]) and len(_shift(base, high - low)) < high - low:
            runs[high - 1] = low
    code = list(base.setup)
    digit = len(plan) - 1
    while digit >= 0:
        if digit in runs:
            code += _shift(base, digit + 1 - runs[digit])
            digit = runs[digit] - 1
            continue
        if digit < len(plan) - 1:
            code.append(f"b=b*{base.registers[radix]}")
        code += [f"b=b{term}" for term in plan[digit]]
        digit -= 1
    return [*code, *base.finish]


def _lookup(n: int, essential: list[int], *, flips: int = 0) -> list[str]:
    """Return the code shifting ``b`` right by the essential bits of ``i - 1``.

    ``c`` must start at 2 and stays there; ``e`` holds Q-1 and squares by (Q-1)(Q+1).
    The counter alternates with its quotient scratch, removing copies.
    An ignored input's bit is dropped from the counter unused; rounds stop at the
    most significant essential input.  Every divisor is 2 or
    ``1 + bit * (Q - 1)``, never 0, until the halt. A bit in ``flips``
    uses ``Q - bit * (Q - 1)`` for that input.
    """
    code = ["i=i-a", "e=a*a"]
    counter, scratch = "i", "d"
    left = len(essential)
    for k in range(n - 1, (essential or [n])[0] - 1, -1):
        if k not in essential:
            code.append(f"{counter}={counter}/c")
            continue
        code += [
            f"{scratch}={counter}/c",
            f"{counter}={counter}-{scratch}",
            f"{counter}={counter}-{scratch}",
            f"{counter}={counter}*e",
        ]
        if flips & (1 << (n - 1 - k)):
            code.append(f"{counter}=e-{counter}")
        code += [f"{counter}={counter}+a", f"b=b/{counter}"]
        left -= 1
        if left:
            code += [f"{counter}=e+c", f"e=e*{counter}"]
        counter, scratch = scratch, counter
    # A retained divisor Q means b was divided by Q already; otherwise it
    # is only 1. Its overlap with the even table copy stays within 2T bits.
    return [
        *code,
        "e=b/c",
        "e=e*c",
        "i=b-e",
        "e=e-e",
        "e=e/e",
    ]


def blindfolded_arithmetic(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for input ``row + 1``."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "i=i-i;i=i/a" if bit == "0" else "i=i/i;i=i/a"
    essential = essential_inputs(truth_table, n)
    projected = read_at(truth_table, essential, n)
    # A set bit costs an instruction: the complement or reversal may be shorter.
    candidates: list[list[str]] = []
    prefix = background_prefixes(projected) if len(projected) >= 256 else ()
    masks = dict.fromkeys((0, len(projected) - 1, *(mask for mask, _ in prefix)))
    for mask in masks:
        table = "".join(projected[row ^ mask] for row in range(len(projected)))
        flips = sum(
            1 << (n - 1 - k)
            for i, k in enumerate(reversed(essential))
            if mask & (1 << i)
        )
        lookup = _lookup(n, essential, flips=flips)
        for flip in (False, True):
            bits = table.translate(str.maketrans("01", "10")) if flip else table
            for base in (_OCTAL, _RADIX_32):
                code = _table_integer(bits, base) + lookup
                if flip:
                    code.insert(-2, "i=a-i")
                candidates.append(code)
    # Every instruction is five characters and a separator.
    best = min(candidates, key=len)
    return ";".join(best)


def _wrap(program: str, width: int) -> str:
    return wrap_tokens(program, width, _INSTRUCTION)


def blindfolded_arithmetic_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return blindfolded_arithmetic(request.table)
