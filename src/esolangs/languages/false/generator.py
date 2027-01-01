"""FALSE Boolean generator: the row's index picks an answer, or a loop finds it.

The plain program pushes every answer, reads the row's index and picks with
``O``.  Where shorter, a table that few states answer
(:mod:`esolangs.generation.machine`) leaves their moves on the stack and a loop
picks one an input (:func:`_walk`; two adjacent ones: 32 chars from n=4).
Inputs of one weight pick among one answer a sum (:func:`_weighed`; majority at
n=12: 54 chars, 2026-12-26), and 8 rows are one ``'c``, picked by the inputs above
them and read at one bit (:func:`_chunked`; random 1847 at n=12: 1,532 chars,
2026-12-31).  A byte from 128 up is pushed in digits, since ``'c`` quotes ASCII
only (:data:`_QUOTED`).  The folded decode reads the picked inputs on their raw
bytes and divides the byte to its bit (:data:`_FOLDED`,
[ablations.folded_decode_20261227]).

Size:
    O(1) for a small machine's tables, O(T) for random ones; n=10 parity:
    28 chars, n=10 random 1847: 419 chars.
"""

from __future__ import annotations

import re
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
            _pushes(list(map(int, rows)))
            + f"{index}{_ASCII_ZERO * (len(rows) - 1)}-O.",
            None if found is None else _walk(found),
            _weighed(truth_table, n, ess),
            _chunked(rows, n, ess),
            _chunked(rows, n, ess, folded=True) if _FOLDED else None,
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


#: How many inputs pick by ``O`` from bytes side by side, raced: a level pushes
#: at most 64, so the steps stay O(n).
_PICKED = (4, 5, 6)

#: Fold each input's decode into shared arithmetic: the picked inputs summed on
#: their raw bytes with one offset, the last three dividing the byte to one bit
#: (2026-12-27).
_FOLDED = True

#: Codes no ``'c`` quotes: whitespace and line breaks, which layout splits on.
_SPLIT = frozenset(code for code in range(128) if chr(code).isspace())

#: Codes from here up are spelled in digits, never ``'c``: Wouter's portable
#: interpreter reads the character as a C ``char``, negative past 127 where
#: that is signed, and a UTF-8 source spends two bytes on it (2026-12-31).
_QUOTED = 128


def _chunked(rows: str, n: int, ess: list[int], *, folded: bool = False) -> str | None:
    """Pick the shortest of :func:`_bytes` over :data:`_PICKED`."""
    picks = (_bytes(rows, n, ess, picked, folded=folded) for picked in _PICKED)
    return min(filter(None, picks), key=len, default=None)


def _bytes(
    rows: str, n: int, ess: list[int], picked: int, *, folded: bool = False
) -> str | None:
    """Push 8 rows a character, pick one by ``O`` and shift its bit to 128.

    The inputs above the picked ones choose among the bytes through
    conditionals; the picked and the last three are read where they are used.
    ``folded``: the byte holds row j at bit j; the picked inputs are summed on
    their raw bytes and lose their 48s in one subtraction before ``O``, and the
    last three build the factor 2^j from ``c - 47`` (1 or 2), which divides the
    byte to the answer's bit.
    """
    # The conditionals' inputs are held in variables, and they are letters.
    if ess[-1] >= len(ascii_lowercase):
        return None
    low = min(len(ess), 3)
    size = 1 << low
    high = ess[:-low]
    depth = max(0, len(high) - picked)
    tree = high[:depth]
    ids = subtree_ids(rows)
    later = ess[depth]
    text = [f"^1&{ascii_lowercase[i]}:" if i in tree else "^%" for i in range(later)]
    last: list[int | None] = [None]

    def select(level: int, index: int) -> None:
        if level == depth:
            side = len(ids[-1]) // size >> depth
            for at in reversed(range(index * side, (index + 1) * side)):
                chunk = rows[at * size : (at + 1) * size]
                value = int(chunk[::-1] if folded else chunk.ljust(8, "0"), 2)
                text.append(_byte(value, last[0], "".join(text[-1:])))
                last[0] = value
            return
        zero, one = ids[level + 1][2 * index : 2 * index + 2]
        select(level + 1, 2 * index)
        if not _alike(zero, one):
            # A 1 leaves its bytes on the other's.
            text.append(f"{ascii_lowercase[tree[level]]};[")
            last[0] = None
            select(level + 1, 2 * index + 1)
            text.append("]?")
        last[0] = None

    select(0, 0)
    picks = high[depth:]
    if folded:
        return _folded(text, n, ess, picks, later, low)
    for i in range(later, n):
        if i not in ess:
            text.append("^%")
        elif i in picks:
            rank = picks.index(i)
            text.append(("2*^1&+" if rank else "^1&") + "O" * (i == picks[-1]))
        else:
            weight = 1 << (low - 1 - ess[-low:].index(i))
            text.append(f"^1&{(1 << weight) - 1}*1+*".replace("^1&1*", "^1&"))
    return "".join(text) + "128&0>_."


def _folded(
    text: list[str], n: int, ess: list[int], picks: list[int], later: int, low: int
) -> str:
    """Read the picked and the last inputs on the raw bytes, and divide to the bit.

    The picked sum keeps every input's 48, removed by one ``48 * (2^k - 1)``
    where that is shorter than ``1&`` on each; ``c - 47`` is 1 or 2, so the
    product of the last three's, squared by place, is 2^j for row j.
    """
    k = len(picks)
    offset = _ASCII_ZERO * ((1 << k) - 1)
    shared = k > 0 and 4 * k - 1 + len(str(offset)) < 6 * k - 2
    lows = ess[-low:]
    for i in range(later, n):
        if i not in ess:
            text.append("^%")
        elif i in picks:
            rank = picks.index(i)
            last = i == picks[-1]
            if shared:
                text.append(("2*^+" if rank else "^") + f"{offset}-O" * last)
            else:
                text.append(("2*^1&+" if rank else "^1&") + "O" * last)
        else:
            text.append("$*^47-*" if lows.index(i) else "^47-")
    return "".join(text) + "/1&."


def _byte(value: int, last: int | None, before: str) -> str:
    """Push ``value``: a repeat by ``$``, else an ASCII ``'c`` or its digits."""
    if value == last:
        return "$"
    if value < 10 or value in _SPLIT or value >= _QUOTED:
        return " " * before[-1:].isdigit() + str(value)
    return f"'{chr(value)}"


def _index(n: int, ess: list[int]) -> str:
    """Read ``n`` characters, the essential ones as digits of a binary number."""
    return "".join(
        "^%" if i not in ess else "^" if i == ess[0] else "$+^+" for i in range(n)
    )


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
