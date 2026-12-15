"""Shakespeare Boolean program generator: the table is one number, shifted by the row.

Hamlet is packed with the table as a number whose bit ``r`` is
``table[r]``, by Horner's rule over its non-adjacent form (digits 0, 1, -1; a
third of them nonzero against a half) in sentences of 64 digits: a zero digit
is ``twice``, a one ``the sum of twice ... and joy``, a minus one
``the sum of twice ... and pig``.  Romeo then reads each
input into Juliet and multiplies himself by ``1 + bit * (2**w - 1)``, where
``w`` is that input's weight and ``2**w`` is ``w`` as a power of two reached
by squaring ``2`` (``the square of`` nested ``log2 w`` times).  Romeo ends as
``2**row``; ``Hamlet / Romeo`` taken mod 2 is the answer.  A table with more
ones than zeros packs its complement and subtracts from 1.  A constant run
of 32 or more rows is one step, a product with ``2**L`` (a one run adds
joy before and takes it after), when that packs shorter.  The play is one
line of single-spaced words, so the squarest layout is a plain re-wrap.
On at least 256 retained rows, wider signed digits can reuse off-stage
cast values. The emitted source keeps the shortest pack.

Size:
    n=10 random 1847: 12,390 chars, n=12 random 1847: 34,622 chars.
    at most ``16 * T`` characters for ``T = 2**m`` rows of the essential inputs
    plus ``O(m**2 + n)`` for the readers, so linear in T; n=4 parity: 524 chars.
    At n=16 a zero half takes 197,963 chars against 371,988 unfolded.

Decisions:
    * A stack of ``Remember`` sentences would pop once per row. Packing
      instead assigns once per 64 signed digits and multiplies per kept input.
    * Parity and its complement need no literal: sum the retained inputs
      modulo two. Ignored inputs are still read before the print.
"""

from __future__ import annotations

import tomllib
from collections import Counter
from functools import cache
from pathlib import Path

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Bits packed by one sentence; bounds the parser's nesting.
_CHUNK = 64
_TWO = "old joy"
_HEAD = (
    "Table. Romeo, a man. Juliet, a woman. Hamlet, a prince. "
    "Act I: Reading. Scene I: Reading."
)
_READ = "Romeo: Listen to your heart."


# Named constants are cheaper than repeating their noun expressions.
_DIGITS = {
    -7: ("Venus", "the sum of old old pig and the sum of old pig and pig"),
    -5: ("Puck", "the sum of old old pig and pig"),
    -3: ("Ford", "the sum of old pig and pig"),
    3: ("Ajax", "the sum of old joy and joy"),
    5: ("Page", "the sum of old old joy and joy"),
    7: ("Paris", "the sum of old old joy and the sum of old joy and joy"),
}


def _naf(value: int) -> str:
    """Return ``value`` > 0 in non-adjacent form, most significant digit first.

    Digits are ``1``, ``0`` and ``-`` (minus one); the first is ``1``.
    """
    # Digit i is bit i+1 of 3v less that of v.  Peeling digits off v instead
    # shifts a T-bit integer T times.
    tripled = 3 * value
    plus = f"{(tripled & ~value) >> 1:b}"
    minus = f"{(value & ~tripled) >> 1:0{len(plus)}b}"
    return "".join(
        "1" if p == "1" else "-" if m == "1" else "0"
        for p, m in zip(plus, minus, strict=True)
    )


def _pack(bits: str) -> str:
    """Return the sentences setting Hamlet to the signed-digit number ``bits``.

    ``bits`` starts with ``1``.  Romeo speaks, so ``yourself`` is Hamlet.
    """
    sentences = []
    acc = "joy"
    rest = bits[1:]
    for start in range(0, len(rest), _CHUNK):
        for bit in rest[start : start + _CHUNK]:
            if bit == "0":
                acc = f"twice {acc}"
            else:
                acc = f"the sum of twice {acc} and {'joy' if bit == '1' else 'pig'}"
        sentences.append(f"You are {acc}.")
        acc = "yourself"
    return " ".join(sentences) if rest else "You are joy."


#: Shortest constant run written as a power: ``2**32`` and its product cost
#: about 100 characters against 32 digits of at least ``twice``.
_LEAST_RUN = 32


def _sentences(steps: list[str]) -> str:
    """Return Romeo's sentences applying Horner ``steps`` to Hamlet from zero.

    Each step is a template whose ``{}`` is the number so far; 64 steps fill
    a sentence, as in :func:`_pack`.
    """
    sentences = []
    acc = "nothing"
    for start in range(0, len(steps), _CHUNK):
        for step in steps[start : start + _CHUNK]:
            acc = step.format(acc)
        sentences.append(f"You are {acc}.")
        acc = "yourself"
    return " ".join(sentences)


def _scale(length: int) -> str:
    """Return ``2 ** length`` as a product of squared twos, one a set bit."""
    terms = [_power(bit) for bit in range(length.bit_length()) if length >> bit & 1]
    product = terms[0]
    for term in terms[1:]:
        product = f"the product of {term} and {product}"
    return product


def _pack_runs(stored: str) -> str | None:
    """Pack ``stored`` with each constant run of 32+ rows one power of two.

    Rows run from the top: a dense stretch adds its signed digits by
    Horner's rule (a carry out of the stretch adds joy first), a zero run
    multiplies by ``2**L``, and a one run maps ``x`` to ``(x + 1) 2**L - 1``.
    None when no run is long enough.
    """
    runs = constant_spans(stored, _LEAST_RUN)
    if not runs:
        return None
    steps: list[str] = []
    done = len(stored)
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        if stretch := stored[stop:done]:
            digits = _naf(int(stretch[::-1], 2)) if "1" in stretch else ""
            if len(digits) > len(stretch):
                steps.append("the sum of {} and joy")
                digits = digits[1:]
            digits = digits.rjust(len(stretch), "0")
            steps += [
                "twice {}"
                if d == "0"
                else f"the sum of twice {{}} and {'joy' if d == '1' else 'pig'}"
                for d in digits
            ]
        if stop > start:
            power = _scale(stop - start)
            steps.append(
                f"the product of {{}} and {power}"
                if bit == "0"
                else f"the difference between the product of the sum of {{}} "
                f"and joy and {power} and joy"
            )
        done = start
    return _sentences(steps)


def _power(exponent: int) -> str:
    """Return ``2 ** (2 ** exponent)`` as nested squares of two."""
    return "the square of " * exponent + _TWO


def _factor(exponent: int, *, flipped: bool = False) -> str:
    """Return ``1 + bit * (2 ** 2 ** exponent - 1)`` with Juliet holding the bit."""
    bit = "the difference between joy and me" if flipped else "me"
    return (
        f"the sum of joy and the product of {bit} and the difference between "
        f"{_power(exponent)} and joy"
    )


def _windowed_pack(value: int, width: int) -> tuple[str, str]:
    """Use odd signed digits with at least width - 1 zeroes between them."""
    half = 1 << (width - 1)
    # Read windows off the bit string, carrying one past a negative digit:
    # shifting the T-bit value per digit is quadratic.
    bits = f"{value:b}"[::-1] + "0" * (width + 1)
    digits: list[int] = []
    carry = at = 0
    while at + width <= len(bits):
        if int(bits[at]) == carry:
            digits.append(0)
            at += 1
            continue
        window = int(bits[at : at + width][::-1], 2) + carry
        digit = (window + half) % (2 * half) - half
        carry = int(digit < 0)
        digits += [digit] + [0] * (width - 1)
        at += width
    while not digits[-1]:
        digits.pop()
    digits.reverse()

    names = {1: "joy", -1: "pig"}
    cast = []
    used = set(digits)
    setup = []
    for digit, (name, expression) in _DIGITS.items():
        if digit in used:
            names[digit] = name
            cast.append(f"{name}, a man.")
            setup.append(f"[Enter {name}] Romeo: You are {expression}. [Exit {name}]")
    head = _HEAD
    if cast:
        setup.insert(0, "[Exit Hamlet]")
        setup.append("[Enter Hamlet] Romeo:")
        head = _HEAD.replace(" Act", " " + " ".join(cast) + " Act")

    acc = names[digits[0]]
    for start in range(1, len(digits), _CHUNK):
        for digit in digits[start : start + _CHUNK]:
            acc = f"twice {acc}"
            if digit:
                acc = f"the sum of {acc} and {names[digit]}"
        setup.append(f"You are {acc}.")
        acc = "you"
    if len(digits) == 1:
        setup.append(f"You are {acc}.")
    return head, " ".join(setup)


@cache
def _cast_pool() -> tuple[str, ...]:
    """Return non-reserved Shakespeare character names ordered shortest first."""
    words = tomllib.loads((Path(__file__).with_name("words.toml")).read_text())
    reserved = {"romeo", "juliet", "hamlet"}
    return tuple(
        " ".join(word.capitalize() for word in name.split())
        for name in sorted(words["character"], key=lambda s: (len(s), s))
        if name not in reserved
    )


def _signed_expr(value: int) -> str:
    """Build a short NAF noun expression for a nonzero signed integer."""
    pos_noun, neg_noun = ("pig", "joy") if value < 0 else ("joy", "pig")
    bits = _naf(abs(value))
    acc = pos_noun
    for bit in bits[1:]:
        if bit == "0":
            acc = f"twice {acc}"
        else:
            acc = f"the sum of twice {acc} and {pos_noun if bit == '1' else neg_noun}"
    return acc


def _power_expr(exponent: int) -> str:
    """Return ``2 ** exponent`` via nested squares or repeated ``twice``."""
    scaled = _scale(exponent)
    doubled = "twice " * exponent + "joy"
    return scaled if len(scaled) < len(doubled) else doubled


def _windowed_pow_pack(value: int, width: int) -> tuple[str, str] | None:
    """Pack ``value`` with width-``w`` signed digits and named power-of-two shifts."""
    half = 1 << (width - 1)
    bits = f"{value:b}"[::-1] + "0" * (width + 1)
    terms: list[tuple[int, int]] = []
    carry = at = 0
    while at + width <= len(bits):
        if int(bits[at]) == carry:
            at += 1
            continue
        window = int(bits[at : at + width][::-1], 2) + carry
        digit = (window + half) % (2 * half) - half
        carry = int(digit < 0)
        terms.append((at, digit))
        at += width
    terms.reverse()
    shifts = [terms[i][0] - terms[i + 1][0] for i in range(len(terms) - 1)]
    tail_shift = terms[-1][0]
    all_shifts = shifts + ([tail_shift] if tail_shift else [])

    pool = _cast_pool()
    pow_counts = Counter(s for s in all_shifts if s >= 5)
    dig_counts = Counter(d for _, d in terms if abs(d) > 1)
    if len(dig_counts) >= len(pool):
        return None
    max_pows = min(12, len(pool) - len(dig_counts))
    chosen_pows = [s for s, _ in pow_counts.most_common(max_pows)]
    if width >= 5 and width not in chosen_pows and len(chosen_pows) < max_pows:
        chosen_pows.append(width)

    items = sorted(
        [
            *((pow_counts[s], "pow", s) for s in chosen_pows),
            *((cnt, "dig", d) for d, cnt in dig_counts.items()),
        ],
        reverse=True,
    )
    pow_name: dict[int, str] = {}
    dig_name: dict[int, str] = {1: "joy", -1: "pig"}
    cast: list[str] = []
    setup: list[str] = []
    for idx, (_, kind, val) in enumerate(items):
        cname = pool[idx]
        cast.append(f"{cname}, a man.")
        if kind == "pow":
            pow_name[val] = cname
            expr = _power_expr(val)
        else:
            dig_name[val] = cname
            expr = _signed_expr(val)
        setup.append(f"[Enter {cname}] Romeo: You are {expr}. [Exit {cname}]")

    # width >= 5 always names a power, so the cast is never empty.
    setup.insert(0, "[Exit Hamlet]")
    setup.append("[Enter Hamlet] Romeo:")
    head = _HEAD.replace(" Act", " " + " ".join(cast) + " Act")

    def shift_expr(acc: str, s: int) -> str:
        # Shifts are >= 1, and a named power below s never reaches 0.
        while True:
            if s in pow_name:
                return f"the product of {acc} and {pow_name[s]}"
            if s < 5 or not pow_name:
                return "twice " * s + acc
            best_p = max((p for p in pow_name if p <= s), default=0)
            if best_p >= 5:
                acc = f"the product of {acc} and {pow_name[best_p]}"
                s -= best_p
            else:
                return "twice " * s + acc

    ops = [(shifts[i], terms[i + 1][1]) for i in range(len(shifts))]
    if tail_shift:
        ops.append((tail_shift, 0))
    acc = dig_name[terms[0][1]]
    step_chunk = _CHUNK // 2
    for start in range(0, len(ops), step_chunk):
        for s, d in ops[start : start + step_chunk]:
            acc = shift_expr(acc, s)
            if d:
                acc = f"the sum of {acc} and {dig_name[d]}"
        setup.append(f"You are {acc}.")
        acc = "you"
    if not ops:
        setup.append(f"You are {acc}.")
    return head, " ".join(setup)


def _program(
    table: str, n: int, essential: list[int], *, invert: bool, mask: int = 0
) -> str:
    """Return the play for the reduced ``table`` over ``essential`` inputs."""
    m = len(essential)
    stored = "".join("1" if c == ("0" if invert else "1") else "0" for c in table)
    value = int(stored[::-1], 2)
    packed = _pack(_naf(value))
    if (folded := _pack_runs(stored)) is not None and len(folded) < len(packed):
        packed = folded
    head = _HEAD
    if len(stored) >= 256:
        for width in (3, 4):
            candidate_head, candidate = _windowed_pack(value, width)
            if len(candidate_head) + len(candidate) < len(head) + len(packed):
                head, packed = candidate_head, candidate
    if len(stored) >= 1024:
        # Width-5..8 signed digits with named power shifts beat width-4 from n=10
        # ([ablations.windowed_pow_pack]).
        for width in (5, 6, 7, 8):
            built = _windowed_pow_pack(value, width)
            if built is not None and len(built[0]) + len(built[1]) < len(head) + len(
                packed
            ):
                head, packed = built
    parts = [
        head,
        "[Enter Romeo and Hamlet]",
        "Romeo:",
        packed,
        "[Exit Hamlet] [Enter Juliet]",
        "Juliet: You are joy.",
    ]
    for position in range(n):
        parts.append(_READ)
        if position in essential:
            exponent = m - 1 - essential.index(position)
            factor = _factor(exponent, flipped=bool(mask & (1 << exponent)))
            parts.append(f"Juliet: You are the product of yourself and {factor}.")
    bit = (
        "the remainder of the quotient between "
        f"the quotient between Hamlet and yourself and {_TWO}"
    )
    if invert:
        bit = f"the difference between joy and {bit}"
    parts.append(f"Juliet: You are {bit}.")
    parts.append("Open your heart.")
    return " ".join(parts)


def _parity(n: int, essential: list[int], *, invert: bool) -> str:
    """Sum the retained input bits, then print the sum modulo two."""
    parts = [_HEAD, "[Enter Romeo and Juliet]", "Juliet: You are nothing."]
    for position in range(n):
        parts.append(_READ)
        if position in essential:
            parts.append("Juliet: You are the sum of yourself and me.")
    bit = f"the remainder of the quotient between yourself and {_TWO}"
    if invert:
        bit = f"the difference between joy and {bit}"
    parts += [f"Juliet: You are {bit}.", "Open your heart."]
    return " ".join(parts)


def shakespeare(truth_table: str) -> str:
    """Build a Shakespeare program printing ``truth_table[row]`` for the inputs.

    A constant table reads every input into Juliet and prints its bit.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        reads = " ".join([_READ] * n)
        return (
            f"{_HEAD} [Enter Romeo and Juliet] {reads} "
            f"Romeo: You are {'joy' if truth_table[0] == '1' else 'nothing'}. "
            "Open your heart."
        )
    table = read_at(truth_table, essential, n)
    bias = parity_bias(table)
    if bias is not None:
        return _parity(n, essential, invert=bool(bias))
    # A rule, not a race: see [ablations.polarity].
    invert = 2 * table.count("1") > len(table)
    best = _program(table, n, essential, invert=invert)
    if len(table) >= 256:
        for mask, _ in background_prefixes(table):
            shifted = "".join(table[row ^ mask] for row in range(len(table)))
            best = min(
                best, _program(shifted, n, essential, invert=invert, mask=mask), key=len
            )
    return best


def shakespeare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return shakespeare(request.table)
