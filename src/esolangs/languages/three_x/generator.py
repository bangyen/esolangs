"""3x Boolean program generator: a stack of answers, or a state walk.

The answers are pushed in reverse and each set input discards its weight from the
stack, one ``v`` per pair, or a weight of one ahead of larger ones a ``#v``
(:func:`_stack_lookup`).  The weights are the row's, or a
sum's a few of which decide the table, so a symmetric table pushes its answers
by count.  A longer table is stored two rows an entry, and leading inputs pop whole
blocks in a loop (:func:`_pair_lookup`).  A table that few states answer
(:mod:`esolangs.generation.machine`) stores their moves as variables and walks
them, five characters an input (:func:`_walk`).  Raced after those, one
character a row: each run of ones and the zero above it is one entry on a deref
chain, and a walk of the row's number of rows, Horner's left on the stack, pops
entries off the top (:func:`_run_walk`).

Size:
    About 5T/4 characters, an entry costing one to four, or T plus the longest
    run of ones plus 5n + 147 for the run walk;
    n=10 parity: 117 chars,
    n=10 and: 113 chars, n=10 random 1847: 1,232 chars.
    Constants: n + 3 chars and n + 1 commands.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["three_x"]


_ZERO = "333x"  # (3 - 3) / 3
_ONE = "3333x3x"  # (3 - 0) / 3


# 3x's only literal is ``3`` and its only arithmetic is ``x`` (replace the
# top three items ``a, b, c`` with the exact rational ``(c - b) / a``), so a
# constant is a program of the grammar ``C ::= 3 | C C C x``.  A variable key
# only has to be distinct, and keys are 64% of an emitted program, so key
# ``k`` is a named family, not 0, 1, 2, ... (base-3 names cost 4 to 45
# characters for the first ten): ``3``, then ``_ZERO`` wrapped once per
# binary digit of ``k`` after its leading one -- ``c / 3 - 1`` for a 0,
# ``1 - c / 3`` for a 1, each 3 characters.  Every value stays within 3/2,
# so two wrapped words can meet only through the same sign, which strips
# one wrapper from both; a word reaching 0 needs a 3; and the opposite
# signs need two values summing to 6.  Keys are therefore distinct, and key
# ``k`` costs ``4 + 3 * (bit_length(k) - 1)`` characters: the shortest
# grammar enumeration's lengths (1, 4, 7, 7, 10 x4, ...) without the search.
def _constant(k: int) -> str:
    """Return key ``k``'s constant program; values are distinct per ``k``."""
    if k == 0:
        return "3"
    code = _ZERO
    for digit in bin(k)[3:]:
        code = "33" + code + "x" if digit == "0" else "3" + code + "3x"
    return code


def three_x(truth_table: str) -> str:
    """Build a 3x program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first).
    """
    n = _validate_truth_table(truth_table)
    if constant := _constant_table(truth_table, n):
        return constant
    used = essential_inputs(truth_table, n)
    lookup = input_weights(truth_table, n, essential=used)
    sums = [_stack_lookup(each.weights, each.outputs) for each in signed_sums(lookup)]
    walk = _walk(truth_table, n)
    base = _stack_lookup(lookup.weights, lookup.table)
    others = [_pair_lookup(lookup.weights, lookup.table), walk]
    others.append(_run_walk(truth_table, n) if _RUN_WALK else None)
    return min([base, *sums, *filter(None, others)], key=len)


def _constant_table(table: str, n: int) -> str | None:
    return "?" * n + f"[{table[0]}]" if len(set(table)) == 1 else None


def _codes(states: int) -> list[str]:
    """Return a constant a state, its answer's key and two move keys apart.

    State ``s`` keeps its move on bit ``x`` under ``(x - s) / 3`` and its
    answer under ``s``.  Name ``k``'s value is in thirds to its count of digits, in
    lowest terms, and move keys have one digit more, so a move key can only be
    another's move key, where the two values differ by 1, or the value of a name a
    digit longer.  Values are within 3/2 and over 1/2, below 0 where ``k`` ends
    in a binary 0, so no two of a length differ by 1, and the other meets only
    where the short name ends in 0 and the long one in 11.  Names ending in 11
    are left out, and 1, 2 and 6, which meet themselves or the name 0; without
    2, 3 and 7 meet none.
    """
    names = [0, 3, 4, 5, 7, *(4 * at // 3 for at in range(6, states + 1))]
    return [_constant(k) for k in names[:states]]


def _walk(table: str, n: int) -> str | None:
    """Return the program walking a state machine, five characters an input.

    The state on top and the bit read make the next state's key.
    """
    found = machine(table)
    if found is None:
        return None
    code = _codes(len(found.answers))
    parts = [
        "3" + code[state] + bit + "x" + code[to] + "v"
        for bit, row in zip((_ZERO, _ONE), found.moves, strict=True)
        for state, to in enumerate(row)
        if to is not None
    ]
    parts += [
        code[state] + (_ONE if answer else _ZERO) + "v"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    return "".join(parts) + code[found.start] + "3#?x^" * n + "^!"


def _stack_lookup(weights: Sequence[int], table: str) -> str:
    """Push the answers, then discard each set input's weight of stack entries.

    A 0 is pushed as 3 and a 1 as 0, which the last ``3#3x`` divides back.  A
    negative weight's go on a 0: the guard is ``(bit - 1) / 3``.  A weight of
    one before any larger weight stores its entry under the bit and exits on
    ``3^``, still 0 (:data:`_GUARD_ONE`).
    """
    # Set key 3 to zero before pushing: 3^ is zero and 3 is three.
    parts = ["3" + _ZERO + "v", table[::-1].replace("1", "3^").replace("0", "3")]
    clean = True  # no drop yet, so no entry 3 has been a key
    for weight in weights:
        if weight:
            size = abs(weight)
            test = "?" if weight > 0 else f"33{_ZERO}3x?x"
            if size == 1 and clean and _GUARD_ONE:
                parts.append(test + "(#v3^)3v")
                continue
            # v drops two values. At an odd weight the first pair includes the
            # test bit. Even weights discard it first. Both guard exits leave zero.
            drop = ("3v" if size % 2 == 0 else "") + "v" * ((size + 1) // 2)
            parts.append(test + "(" + drop + _ZERO + ")3v")
            clean = False
        else:
            parts.append("?3v")
    return "".join(parts) + "3#3x!"


#: Drop a weight-one entry with ``#v`` and exit on key 3's 0, before any
#: larger drop could store under an entry 3.
_GUARD_ONE = True


#: Make ``3^`` 1, ``3^^`` 2/3 and ``3^^^`` 7/3, so ``k`` carets push symbol ``k``,
#: then store the set answers of symbols 2 and 3, bit ``s`` of symbol ``u`` under
#: ``(s - u) / 3``.  Symbol 1's key is 0, which pops rebind: it waits for the last.
_PAIRS = "33333x3xv3^33^3xv3^^3^3^^3xv333^^^x333xv333^^x333xv33^^^3^x333xv"


def _block_inputs(steps: int) -> int:
    """Return how many of the ``steps`` inputs before the last pop whole blocks.

    One over k blocks takes 5k + 4 characters, and a block 4 for its zero; one
    over w entries takes about w / 2 + 11.
    """
    return max(0, (steps - 4) // 2)


def _pair_lookup(weights: Sequence[int], table: str) -> str | None:
    """Push two rows an entry, discard by blocks, then look the pair up.

    Entries are nonzero, so ``(v)`` pops a block's pairs up to the zero that
    ends it, from an even count.  The last bit the table reads and the entry left
    on top form a key; a variable is 3 until set, and 3 prints as 0.
    """
    if len(table) < 8:
        return None
    last = weights.index(1)
    entries = ["3" + "^" * int(table[i : i + 2], 2) for i in range(0, len(table), 2)]
    block = len(entries) >> _block_inputs(len(entries).bit_length() - 1)
    stored = [
        "".join(entries[at : at + block][::-1]) for at in range(0, len(entries), block)
    ]
    parts = [_PAIRS, _ZERO.join(reversed(stored))]
    for weight in weights[:last]:
        size = weight // 2
        if not size:
            parts.append("?3v")
        elif size >= block:
            # The last block's zero closes the guard.
            parts.append(f"?({'v'.join(['3(v)'] * (size // block))})3v")
        else:
            drop = "v" if size == 1 else "3v" + "v" * (size // 2)
            parts.append(f"?({drop}{_ZERO})3v")
    ignored = "?3v" * (len(weights) - 1 - last)
    return "".join(parts) + f"{2 * _ZERO}v3#?x^{ignored}3#3x!"


#: Race :func:`_run_walk` (one character a row) after the shipped routes.
_RUN_WALK = True
# Constants, the shortest spellings under ``C ::= 3 | C C C x`` found once by
# notes/size-round-15/three_x/consts.py and consts2.py.
_NEG1 = "33333xx"  # -1
_THIRD = "3333x3333x3xx"  # 1/3
_NEG2 = "333333x3x3333xxx"  # -2
# -1/2, frozen from a search: notes/size-round-26/three_x/negh.py 22 enumerated
# every value of ``C ::= 3 | C C C x`` up to 22 characters, each subterm's value
# kept to |numerator| < 10**5 and denominator < 10**3, and this 19-character
# spelling is the shortest it found (1/2 is 19 as well).
_NEG_HALF = "3333333x3xx3333xx3x"
#: Set ``var[w] = 3 - 3w`` along the chain from w = 3 while key 0 holds ``w``,
#: one pass a marker under it, each popped into key -1.
_CHAIN = (
    f"{_ZERO}^{_THIRD}{_ZERO}^{_ONE}xv"  # var[w] = (1 - w) / (1/3)
    f"{_ZERO}{_ZERO}^^v"  # key 0 := var[w]
    f"{_NEG1}#v"  # pop one marker
)
#: Key 3 := -1/2, then Horner: the first input is ``(b - 0) / (-1/2)`` and each
#: later one ``(b - J) / (-1/2) = 2J - 2b``, so J = -2I is left on the stack.
_HORNER = "3" + _NEG_HALF + "v3^333x?x"
_HORNER_STEP = "3^#?x"
#: Step the top entry back, ``(3 - t) / 3``, and pop it where that gives 0.
_STEP = "3#3x(333x)3v"
#: While J is nonzero: J + 2 (``(-2 - J) / -1``) into key 3, step the entry
#: under it, push J back.  Leaves the entry and J's 0.
_ROWS = "(" + _NEG1 + "#" + _NEG2 + "x3#v" + _STEP + "3^)"
#: From [entry, 0]: ``(3 - e) / 3`` is 0 iff the entry is 3, the row's 0; else
#: the loop pops it and pushes 1 under the 0, and the swap prints the answer.
_ANSWER = "#3#3x(3v3333x3x#)#!"


def _run_walk(table: str, n: int) -> str | None:
    """Return the table one character a row, walked by the row number.

    A row 0 is a ``3`` and a row 1 a ``^``, pushed from the last row, so a run of
    ones and the zero above it is one entry ``3^..^``: a deref chain whose values
    ``w1 = 3, w(k+1) = 3 - 3 w(k)`` a loop over the longest run's markers sets.
    Horner over every input leaves J = -2I on the stack (key 3 holds -1/2);
    each of the I rows adds 2 to J and steps the top entry back by
    ``(3 - t) / 3``, popping it at 0, so the entry left on top is 3 exactly when
    the row is 0.  Where the longest run's square exceeds T the chain's variables
    would hold more than O(T) bits, so the route stands down.
    """
    text = "".join("3" if bit == "0" else "^" for bit in reversed(table))
    if table[-1] == "1":
        text = "3" + text
    longest = max(len(run) for run in text.split("3"))
    if longest * longest > len(table):
        return None
    chain = _ZERO + "3" * longest + "(" + _CHAIN + ")3v" if longest else ""
    horner = _HORNER + _HORNER_STEP * (n - 1)
    return chain + text + horner + _ROWS + _ANSWER


def three_x_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return three_x(request.table)
