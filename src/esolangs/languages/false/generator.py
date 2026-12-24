"""FALSE Boolean generator: the row's index picks an answer, or a loop finds it.

The plain program pushes every answer, reads the row's index and picks with
``O``.  Where shorter, only the rows answering 1 are held, as the gaps between
them, and a loop takes those off the index (:func:`_listed`; sixteen random ones
at n=12: 114 chars), or a table that few states answer
(:mod:`esolangs.generation.machine`) leaves their moves on the stack and a loop
picks one an input (:func:`_walk`; two adjacent ones: 32 chars from n=4).
Inputs of one weight pick among one answer a sum (:func:`_weighed`; majority at
n=12: 54 chars), and 32 rows are one number, picked by the inputs above them and
read at one bit (:func:`_chunked`; a random table at n=12: 2,034 chars).

Size:
    O(1) for a small machine's tables, O(T) for random ones; n=10 parity:
    28 chars, n=10 random 1847: 571 chars.
"""

from __future__ import annotations

import re
from itertools import pairwise
from string import ascii_lowercase

from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    subtree_ids,
)
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.reflow import wrap_program
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import _FALSE_COMMAND, _join_tokens, balance_score
from esolangs.runtime._program import Program


def false(truth_table: str, width: int | None = None) -> str:
    """Return a FALSE program computing ``truth_table``.

    Reads ``n`` characters, one ``0``/``1`` per input in table order, and prints
    the answer digit.
    """
    n = _validate_truth_table(truth_table)
    ess = essential_inputs(truth_table, n)
    program = _constant(truth_table) if not ess else None
    if program is None:
        rows = read_at(truth_table, ess, n)
        index = _index(n, ess)
        found = machine(truth_table)
        programs = (
            _pushes(list(map(int, rows))) + f"{index}{_base(rows)}-O.",
            _listed(rows, index),
            None if found is None else _walk(found),
            _weighed(truth_table, n, ess),
            _chunked(rows, n, ess),
        )
        program = min(filter(None, programs), key=len)
    return program if width is None else wrap_program(program, "false", width)


def _constant(table: str) -> str | None:
    """Read every input and print the one answer."""
    return "^" * (len(table).bit_length() - 1) + table[0] + "."


def _walk(found: Machine) -> str:
    """Walk a state machine's table left on the stack, one loop to the input's end.

    A state is the depth of its move on 0, with its answer above and its move on 1
    below, so adding the bit read picks the move, and the end of input's ``-1`` the
    answer.  ``~`` makes that ``-1`` the loop's only false flag.
    """
    entries = [
        entry
        for zero, one, answer in zip(*found.moves, found.answers, strict=True)
        for entry in (int(bool(answer)), 3 * (zero or 0) + 1, 3 * (one or 0) + 1)
    ]
    return _pushes([3 * found.start + 1, *entries]) + "[^$~][1&+O]#+O."


def _weighed(table: str, n: int, ess: list[int]) -> str | None:
    """Pick an answer by a weighted sum of the inputs, one answer a sum."""
    lookups = signed_sums(input_weights(table, n, essential=ess))
    return min(map(_picked, lookups), key=len, default=None)


def _picked(lookup: SignedSum) -> str:
    """Pick an answer by the weighted sum; the bytes' 48s leave with the weights'."""
    reads, seen = [], False
    for weight in lookup.weights:
        scale = f"{abs(weight)}*" if abs(weight) > 1 else ""
        add = "+" * seen if weight > 0 else "-" if seen else "_"
        reads.append(f"^{scale}{add}" if weight else "^%")
        seen = seen or bool(weight)
    base = _ASCII_ZERO * sum(lookup.weights) + lookup.low
    shift = f"{abs(base)}{'-' if base > 0 else '+'}" if base else ""
    return " ".join(reversed(lookup.outputs)) + "".join(reads) + f"{shift}O."


def _alike(zero: int, one: int) -> bool:
    """Say whether two halves are one subtable, so that their bit is ignored."""
    return zero == one


def _chunked(rows: str, n: int, ess: list[int]) -> str | None:
    """Select 32 rows as one number and multiply the row's bit into its sign.

    The product of the five factors wraps only at its exact 2**31 endpoint.
    """
    # Each input is held in a variable, and they are letters.
    if ess[-1] >= len(ascii_lowercase):
        return None
    low = min(len(ess), 5)
    size = 1 << low
    high = [ascii_lowercase[at] for at in ess[:-low]]
    ids = subtree_ids(rows)
    text = [f"^1&{ascii_lowercase[i]}:" if i in ess else "^%" for i in range(n)]

    def select(level: int, index: int) -> None:
        if level == len(high):
            value = int(rows[index * size : (index + 1) * size].ljust(32, "0"), 2)
            text.append(f"{value ^ 0xFFFFFFFF}~" if value >> 31 else str(value))
            return
        zero, one = ids[level + 1][2 * index : 2 * index + 2]
        select(level + 1, 2 * index)
        if not _alike(zero, one):
            # A 1 leaves its number on the other's.
            text.append(f"{high[level]};[")
            select(level + 1, 2 * index + 1)
            text.append("]?")

    select(0, 0)
    for rank, at in enumerate(ess[-low:]):
        weight = 1 << (low - 1 - rank)
        text.append(f"{ascii_lowercase[at]};{(1 << weight) - 1}*1+*")
    return "".join(text) + "0\\>1&."


def _index(n: int, ess: list[int]) -> str:
    """Read ``n`` characters, the essential ones as digits of a binary number."""
    return "".join(
        "^%" if i not in ess else "^" if i == ess[0] else "$+^+" for i in range(n)
    )


def _base(rows: str) -> int:
    """Return what the characters' codes add to the index."""
    return _ASCII_ZERO * (len(rows) - 1)


def _listed(rows: str, index: str) -> str | None:
    """Hold only the rows that answer 1, as the gaps between them.

    The gaps lie on the stack above a last one, and the loop takes them off the
    row's index one at a time.  At a listed row the index is 0, and there or at
    the last gap, 0, their product ends the loop.
    """
    # Later products stay below 32 bits.
    if len(rows) > 1 << 15:
        return None
    base = _base(rows)
    listed = [row for row, bit in enumerate(rows) if bit == "1"]
    first, shift = base + listed[0], ""
    if _low_zeros(first) + _most_low_zeros(base, base + len(rows)) >= 32:
        # The first product could be 0 modulo 2**32: index from 1 instead.
        first, shift = listed[0] + 1, f"{base - 1}-"
    gaps = [first, *(after - row for row, after in pairwise(listed)), 0]
    return f"{_pushes(gaps)}{index}{shift}[$2O*][\\-]#0=_."


def _low_zeros(value: int) -> int:
    """Return how many low bits of a positive ``value`` are 0."""
    return (value & -value).bit_length() - 1


def _most_low_zeros(start: int, stop: int) -> int:
    """Return the most low zero bits of a number from ``start`` to ``stop - 1``."""
    zeros = 0
    while (stop - 1) >> zeros + 1 << zeros + 1 >= start:
        zeros += 1
    return zeros


def _pushes(entries: list[int]) -> str:
    """Push ``entries``, the first on top, a repeated one by ``$``.

    One that is a printable character's code is that character quoted.
    """
    text = []
    last = None
    number = False
    for entry in reversed(entries):
        if entry == last:
            text.append("$")
            number = False
        elif 32 < entry < 127:
            text.append(f"'{chr(entry)}")
            number = False
        else:
            text.append(f" {entry}" if number else str(entry))
            number = True
        last = entry
    return "".join(text)


def _balance(default: str) -> str:
    """Compare the default with its balanced token fit."""
    tokens = re.findall(_FALSE_COMMAND, default)
    width = balanced_token_width(tokens, minimum=2)
    return min(default, _join_tokens(tokens, width, ""), key=balance_score)


def false_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return false(request.table, request.width)


def false_balance_request(request: BalanceRequest) -> Program:
    """Lay out source through the declared balance request interface."""
    return _balance(request.text_source())
