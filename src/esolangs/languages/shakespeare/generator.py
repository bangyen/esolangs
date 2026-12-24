"""Shakespeare Boolean program generator: the table on a stack, or one number.

The shortest wins.  A stored table (``stored.py``) pushes a word of 2 to 9 rows
a sentence and pops down to the row.  A number has bit ``r`` equal to
``table[r]``, spelled by Horner's rule over its non-adjacent form (digits 0, 1,
-1; a third of them nonzero against a half): a zero digit is ``twice``, a one
``the sum of joy and twice``, a minus one ``the sum of pig and twice``.  Each
input squares the listener and doubles it if set, which leaves ``2**row``; the
number divided by that, mod 2, is the answer.  A constant run of 32 or more
rows is one step, a product with ``2**L`` (a one run adds joy before and takes
it after), when that packs shorter.  The complement's number subtracts from 1.
The table upside down races too, times ``2**row`` over ``2**(T-1)``: NAND's
number becomes ``joy``, 1,294 -> 1,098 chars at n=8.
A table symmetric in its essential inputs doubles the listener without
squaring it, which leaves ``2**count``, under a number of its ``m + 1``
answers by count: majority at n=12, 7,719 -> 1,270 chars.  Inputs that
interchange only within classes share a weight w, each class one digit of
the row, and multiply by ``1 + (2**w - 1) x`` (:func:`counted_lookup`).
A table that few states answer (:mod:`esolangs.generation.machine`) walks them,
one scene for every input (``walk.py``): two adjacent ones at n=12
6,813 -> 612 chars.  Two numbers' bits go in step, the first one's on a stack:
a < b on six bits each, 2,418 -> 1,058 chars.
Where the leading inputs leave only two tables, one number finds which and a
second takes that bit for its first read, and so on (:func:`_split`; ``f ^ g ^
h`` over thirds at n=12: 2,268 chars, 2,983 as two).

No space follows a full stop, and the cast take the shortest names.

Size:
    n=10 random 1847: 5,106 chars, n=12 random 1847: 14,629 chars.
    O(T) characters: a word of seven rows takes at most 23; n=4 parity: 378 chars.

Decisions:
    * Parity and its complement need no literal: sum the retained inputs
      modulo two. Ignored inputs are still read before the print.
"""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.machine import halves_machine, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.shakespeare.stored import power, stored_play
from esolangs.languages.shakespeare.walk import halves_plays, walk_plays
from esolangs.runtime._program import Program

_HEAD = "T.Ajax,a.Ford,a.Act I:a.Scene I:a.[Enter Ajax and Ford]"
_LISTEN = "Listen to your heart."
_OPEN = "Open your heart."
_LOW_BIT = "the remainder of the quotient between {} and old joy"
#: Steps a number may nest; the parser's depth is Python's recursion limit.
_DEEPEST = 512
#: Shortest constant run written as a power: ``2**32`` and its product cost
#: about 60 characters against 32 digits of at least ``twice``.
_LEAST_RUN = 32


@cache
def _cast_pool() -> tuple[str, ...]:
    """Return the Shakespeare character names, shortest first."""
    words = tomllib.loads((Path(__file__).with_name("words.toml")).read_text())
    return tuple(
        " ".join(word.capitalize() for word in name.split())
        for name in sorted(words["character"], key=lambda s: (len(s), s))
    )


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


def _number(stored: str) -> str | None:
    """Spell the number whose bit ``r`` is ``stored[r]``, or None if too deep.

    Rows run from the top: a dense stretch adds its signed digits by
    Horner's rule (a carry out of the stretch adds joy first), a zero run
    multiplies by ``2**L``, and a one run maps ``x`` to ``(x + 1) 2**L - 1``.
    """
    folded = _steps(stored, constant_spans(stored, _LEAST_RUN))
    spelled = [_nest(steps) for steps in (folded, _steps(stored, [])) if steps]
    return min(filter(None, spelled), key=len, default=None)


def _steps(stored: str, runs: list[tuple[int, int, str]]) -> list[tuple[str, str]]:
    """Return what each step writes before and after the number so far."""
    steps: list[tuple[str, str]] = []
    done = len(stored)
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        if stretch := stored[stop:done]:
            digits = _naf(int(stretch[::-1], 2)) if "1" in stretch else ""
            # A carry out of the stretch: the digits are one longer, never more.
            if len(digits) == len(stretch) + 1:
                steps.append(("the sum of joy and ", ""))
                digits = digits[1:]
            for digit in digits.rjust(len(stretch), "0"):
                noun = {"0": "", "1": "the sum of joy and ", "-": "the sum of pig and "}
                steps.append((noun[digit] + "twice ", ""))
        if stop > start:
            product, scale = "the product of ", f" and {power(stop - start)}"
            if bit == "1":
                product = f"the difference between {product}the sum of joy and "
                scale += " and joy"
            steps.append((product, scale))
        done = start
    return steps


def _nest(steps: list[tuple[str, str]]) -> str | None:
    """Apply ``steps`` to zero, the first innermost."""
    at = 0
    core = "zero"
    while at < len(steps):
        before, after = steps[at]
        if core == "zero":
            # Nothing doubles or scales to nothing; joy is the first one.
            if before.startswith("the sum of joy"):
                core = "joy"
            elif before.startswith("the diff"):
                core = f"the difference between {after[5:-8]} and joy"
        elif core == "joy" and before == "twice ":
            core = "old joy"
        else:
            break
        at += 1
    rest = steps[at:]
    if len(rest) > _DEEPEST:
        return None
    heads = "".join(before for before, _ in reversed(rest))
    return heads + core + "".join(after for _, after in rest)


def _packed(
    table: str,
    used: list[bool],
    *,
    invert: bool,
    reverse: bool = False,
    weights: tuple[int, ...] | None = None,
    given: bool = False,
) -> str | None:
    """Return the play dividing one number by ``2**row``.

    With ``reverse`` the number stores the table upside down and is
    multiplied by ``2**row`` and divided by ``2**(T-1)`` instead.  With
    ``weights``, one an input, the row is the set inputs' summed weights:
    an input of weight w multiplies by ``1 + (2**w - 1) x``.  With
    ``given``, the play goes on: Ford already holds the first input.
    """
    stored = table.translate(str.maketrans("01", "10")) if invert else table
    if reverse:
        stored = stored[::-1]
    number = _number(stored)
    if number is None:
        return None
    play = "" if given else _HEAD + "Ajax:You are joy."
    listener = "you" if weights else "the square of you"
    for at, (kept, weight) in enumerate(zip(used, weights or used, strict=True)):
        first = given and not at
        if not first:
            play += f"Ford:{_LISTEN}"
        if kept:
            # A given bit is in Ford, and the number it multiplies is 1.
            name = "you" if first else "I"
            factor = f"the sum of {name} and joy"
            if weights and weight > 1:
                step = f"the difference between {power(weight)} and joy"
                factor = f"the sum of joy and the product of {name} and {step}"
            if weights and weight < 0:
                # Doubles on a zero: 2**w less 2**w - 1 times the bit.
                step = f"the difference between {power(-weight)} and joy"
                part = name if weight == -1 else f"the product of {name} and {step}"
                factor = f"the difference between {power(-weight)} and {part}"
            if not first:
                factor = f"the product of {listener} and {factor}"
            play += f"Ajax:You are {factor}."
    if reverse:
        top = power(len(table) - 1)
        bit = _LOW_BIT.format(
            f"the quotient between the product of {number} and you and {top}"
        )
    else:
        bit = _LOW_BIT.format(f"the quotient between {number} and you")
    if invert:
        bit = f"the difference between joy and {bit}"
    return f"{play}Ajax:You are {bit}.{_OPEN}"


def _parity(used: list[bool], *, invert: bool, given: bool = False) -> str:
    """Sum the retained input bits, then print the sum modulo two."""
    play = "" if given else _HEAD
    if invert:
        play += "Ajax:You are the sum of joy and you." if given else "Ajax:You are joy."
    for kept in used[given:]:
        play += f"Ford:{_LISTEN}"
        if kept:
            play += "Ajax:You are the sum of I and you."
    return f"{play}Ajax:You are {_LOW_BIT.format('you')}.{_OPEN}"


def shakespeare(truth_table: str) -> str:
    """Build a Shakespeare program printing ``truth_table[row]`` for the inputs.

    A constant table reads every input into Ford and prints its bit.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if not essential:
        noun = "joy" if truth_table[0] == "1" else "zero"
        return f"{_HEAD}Ajax:{_LISTEN * n}You are {noun}.{_OPEN}"
    table = read_at(truth_table, essential, n)
    used = [position in essential for position in range(n)]
    found = machine(table)
    walks = walk_plays(found, n, essential, _HEAD) if found else []
    if (found := halves_machine(truth_table, n)) is not None:
        walks += halves_plays(found, n, _HEAD)
    bias = parity_bias(table)
    if bias is not None:
        return min(_parity(used, invert=bool(bias)), *walks, key=len)
    plays = _numbers(truth_table, n)
    plays.append(stored_play(table, used, _cast_pool()))
    plays += map(_split, split_chains(truth_table, n))
    return min(filter(None, plays + walks), key=len)


def _split(chain: tuple[str, ...]) -> str | None:
    """Leave each table's answer in Ford, where the next takes its first read."""
    plays = []
    for at, table in enumerate(chain):
        k = len(table).bit_length() - 1
        found = [play for play in _numbers(table, k, given=at > 0) if play]
        if not found:
            return None
        if at < len(chain) - 1:
            found = [play.removesuffix(_OPEN) for play in found]
        plays.append(min(found, key=len))
    return "".join(plays)


def _numbers(truth_table: str, n: int, *, given: bool = False) -> list[str | None]:
    """Return the plays that compute the answer without a stack."""
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    used = [position in essential for position in range(n)]
    bias = parity_bias(table)
    if bias is not None:
        return [_parity(used, invert=bool(bias), given=given)]
    summed = signed_sums(input_weights(truth_table, n, essential=essential))
    plain = SignedSum((), 0, table)
    return [
        _packed(
            lookup.outputs,
            used,
            invert=invert,
            reverse=reverse,
            weights=lookup.weights or None,
            given=given,
        )
        for lookup in [plain, *summed]
        for invert in (False, True)
        for reverse in (False, True)
    ]


def shakespeare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return shakespeare(request.table)
