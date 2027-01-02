"""Whitespace Boolean program generator: divide one literal by a power of two.

The stack holds the packed table and ``p = 2**index``. Each essential input
updates ``p`` to ``p*p*(1+x)``; division by p exposes the answer bit.  An
ignored input is read into heap 0, which no power reaches.  Where few weighted
sums of the inputs decide the table, an input of weight w multiplies ``p`` by
``2**w`` instead (:func:`_summed`).  A table that few states answer
(:mod:`esolangs.generation.machine`) keeps their moves in the heap
(:func:`_walked`).  The shortest program ships, a step used twice or more
as a subroutine.

Size:
    O(T) characters; O(n) commands;
    n=4 parity: 101 chars,
    n=8 random 1847: 357 chars. Constants: 7n+11+b chars, 2n+3 commands,
    b the answer. Workspace is O(T): heap addresses are powers of two.
    Few sums or states: n=8 parity: 145 chars,
    n=8 and: 104 chars.

Decisions:
    ``balance`` pushes the literal in chunks (:func:`_chunked`), a line feed
    ending each, and keeps the default where that is squarer: the one push
    is a line T wide, so its area grew as ``T**2`` (``T**2.00``, n=12 to 14);
    chunked, ``T**0.83`` (balance test tables: side 204 to 365, 103 to 182
    lines, about twice the characters).
"""

from __future__ import annotations

from math import isqrt

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import read_at, readings, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.wrap import balance_score
from esolangs.runtime._program import Program

_SPACE = " "
_TAB = "\t"
_LINE = "\n"

#: The tab/space/line tokens each command is built from, named so a run of
#: whitespace at the emission site cannot silently become another command.
_DUP = _SPACE + _LINE + _SPACE
_SWAP = _SPACE + _LINE + _TAB
_ADD = _TAB + _SPACE + _SPACE + _SPACE
_SUB = _TAB + _SPACE + _SPACE + _TAB
_MUL = _TAB + _SPACE + _SPACE + _LINE
_DIV = _TAB + _SPACE + _TAB + _SPACE
_MOD = _TAB + _SPACE + _TAB + _TAB
_STORE = _TAB + _TAB + _SPACE
_RETRIEVE = _TAB + _TAB + _TAB
_OUT_NUM = _TAB + _LINE + _SPACE + _TAB
_READ_NUM = _TAB + _LINE + _TAB + _TAB
_END = _LINE * 3
_CALL = _LINE + _SPACE + _TAB
_MARK = _LINE + _SPACE + _SPACE
_RETURN = _LINE + _TAB + _LINE


def _push(value: int) -> str:
    """Return the push of a non-negative ``value``: a sign token, then binary."""
    digits = f"{value:b}" if value else ""
    bits = "".join(_TAB if digit == "1" else _SPACE for digit in digits)
    return _SPACE + _SPACE + _SPACE + bits + _LINE


#: Reads an ignored input into heap 0.  No heap address is negative: the
#: reference VM.hs ``store`` recurses from the address down to 0, so a store
#: below 0 never returns.
_SKIP = _push(0) + _READ_NUM


def _repeated(steps: list[str]) -> list[str]:
    """Return the steps written as subroutines: those used twice or more."""
    return [step for step in dict.fromkeys(steps) if steps.count(step) > 1]


def _program(
    start: str, reads: dict[int, str], answer: str, n: int, skip: str = _SKIP
) -> str:
    """Join a program's ``start``, a step an input, and ``answer``.

    ``reads`` leaves out the ignored inputs, which ``skip`` reads.  A
    subroutine's label is its rank in spaces.
    """
    shared = _repeated(list(reads.values()))
    calls = {step: _SPACE * rank + _LINE for rank, step in enumerate(shared)}
    parts = [start]
    for i in range(n):
        step = reads.get(i, skip)
        parts.append(_CALL + calls[step] if step in calls else step)
    parts += [answer, _END]
    parts += [_MARK + label + step + _RETURN for step, label in calls.items()]
    return "".join(parts)


def _chunked(value: int, width: int) -> str:
    """Push ``value`` as ``width``-bit chunks, most significant first.

    Each chunk after the first is ``push 2**width; mul; push chunk; add``:
    three more lines, none wider than ``width + 8``.
    """
    bits = f"{value:b}"
    head = len(bits) % width or width
    parts = [_push(int(bits[:head], 2))]
    for start in range(head, len(bits), width):
        chunk = int(bits[start : start + width], 2)
        parts.append(_push(1 << width) + _MUL + _push(chunk) + _ADD)
    return "".join(parts)


def _divided(
    table: str, reads: dict[int, str], n: int, *, balance: bool = False
) -> str:
    """Print the bit of ``table`` that the power ``reads`` builds divides to.

    ``balance`` pushes the literal in chunks whose width ``c`` solves
    ``c + 8 = 2 * lines``, the widest line against twice the height, with
    ``lines = H + 3 * (B / c - 1)`` for the ``H`` lines of the one-push
    program and the literal's ``B`` bits; then evens the chunks out.
    """
    value = int(table[::-1], 2)
    answer = _DIV + _push(2) + _MOD + _OUT_NUM
    program = _program(_push(value) + _push(1), reads, answer, n)
    if not balance:
        return program
    bits = value.bit_length()
    lean = 2 * program.count(_LINE) - 12
    width = (lean + isqrt(lean * lean + 24 * bits)) // 2 + 1
    width = -(-bits // -(-bits // max(width, 1)))
    return _program(_chunked(value, width) + _push(1), reads, answer, n)


def _scaled(weight: int) -> str:
    """Read an input at the power, which a 1 multiplies by ``2**weight``.

    A negative weight multiplies it by ``2**-weight`` on a 0.
    """
    power = 1 << abs(weight)
    scale = _push(power - 1) + _MUL if power > 2 else ""
    add = _push(1) + _ADD if weight > 0 else _push(power) + _SWAP + _SUB
    return _DUP + _READ_NUM + _DUP + _RETRIEVE + scale + add + _MUL


def _summed(
    table: str, essential: list[int], n: int, *, balance: bool = False
) -> str | None:
    """Index the outputs by a weighted sum of the inputs, where few decide."""
    if (summed := signed_sum(table, len(essential))) is None:
        return None
    steps = dict(zip(essential, map(_scaled, summed.weights), strict=True))
    return _divided(summed.outputs, steps, n, balance=balance)


def _walked(table: str, essential: list[int], n: int) -> str | None:
    """Move a small state machine's state, an address, once an input.

    State ``s`` is address ``4s``, or ``4s + 2`` where it answers 1: its cell
    holds its move on 0 and the next its move on 1.  An input is read into
    the least address no move holds and added to the state.
    """
    if (found := machine(table)) is None:
        return None
    place = [4 * state + 2 * bool(bit) for state, bit in enumerate(found.answers)]
    moves = [
        _push(place[state] + bit) + _push(place[to]) + _STORE
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    ]
    held = {
        place[state] + bit
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    }
    cell = _push(min(set(range(len(held) + 1)) - held))
    skip = cell + _READ_NUM
    step = skip + cell + _RETRIEVE + _ADD + _RETRIEVE
    answer = _push(2) + _DIV + _push(2) + _MOD + _OUT_NUM
    start = "".join(moves) + _push(place[found.start])
    return _program(start, dict.fromkeys(essential, step), answer, n, skip)


def _candidates(truth_table: str, n: int, *, balance: bool) -> list[str]:
    """Every route's program for each reading of the table."""
    programs: list[str | None] = []
    for used in readings(truth_table, n):
        table = read_at(truth_table, used, n)
        power = dict.fromkeys(used, _DUP + _MUL + _scaled(1))
        programs += [
            _divided(table, power, n, balance=balance),
            _summed(table, used, n, balance=balance),
            _walked(table, used, n),
        ]
    return list(filter(None, programs))


def whitespace(truth_table: str) -> str:
    """Build a Whitespace program printing ``truth_table[row]`` for the inputs.

    A read uses the squared power as its heap address, then multiplies that
    power by 1+x. Final line feeds are command tokens and must be preserved.
    """
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        literal = _push(int(constant))
        return literal + (_DUP + _READ_NUM) * n + _OUT_NUM + _END
    return min(_candidates(truth_table, n, balance=False), key=len)


def whitespace_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return whitespace(request.table)


def whitespace_balance_request(request: BalanceRequest) -> Program:
    """Return the squarest of the default and every route with a chunked literal."""
    default = request.text_source()
    if constant_output(request.table) is not None:
        return default
    n = _validate_truth_table(request.table)
    chunked = _candidates(request.table, n, balance=True)
    return min([default, *chunked], key=balance_score)
