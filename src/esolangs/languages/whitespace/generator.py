"""Whitespace Boolean program generator: divide one literal by a power of two.

The stack holds the packed table and ``p = 2**index``. Each essential input
updates ``p`` to ``p*p*(1+x)``; division by p exposes the answer bit. Repeated
input steps share one subroutine; ignored inputs are read into heap 0.
A constant run of 64 or more rows is computed instead of pushed, ``2**L`` by
squaring, when that is shorter; a repeated quarter is not shared.  Inputs
that interchange only within classes count by a weight a class
(:func:`_classed`; two classes of six: 214 chars against 4,201).  A table that
few states answer (:mod:`esolangs.generation.machine`) keeps their moves in the
heap, one subroutine call an input (:func:`_walks`; n=12 two adjacent ones:
171 chars against 2,608), which may take a number's half in step with
another's, held on the stack: a shared bit 1,304 -> 221.
Where the leading inputs leave only two tables, one
lookup finds which and a second reads that bit first, and so on
(:func:`_split`; ``f ^ g ^ h`` over thirds at n=15: 386 chars, 1,266 as two).

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

Size:
    O(T) characters; O(n) commands, plus O(log T) for at most n folded runs;
    n=4 parity: 83 chars,
    n=8 random 1847: 357 chars; n=16 zero half: 33,017 chars against
    65,670 random. Constants: 7n+11+b chars, 2n+3 commands,
    b the answer. Workspace is O(T): heap addresses are powers of two.
    Symmetric tables count set bits: n=8 parity: 103 chars,
    n=8 and: 104 chars.

Decisions:
    The earlier Horner-index reader rejected literal chunking for ``balance``: every
    chunk adds a multiply, an add and a separator line, so a 256-bit table at
    width 80 renders 838 on the squarest-side score against 263 for the one
    literal.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import product

from esolangs.generation.helpers import _validate_truth_table, constant_spans
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.machine import STATES, Machine, machine
from esolangs.generation.projection import (
    background_prefixes,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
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
_CALL = _LINE + _SPACE + _TAB + _LINE
_RETURN = _LINE + _TAB + _LINE


def _push(value: int) -> str:
    """Return the push of a non-negative ``value``: a sign token, then binary."""
    digits = f"{value:b}" if value else ""
    bits = "".join(_TAB if digit == "1" else _SPACE for digit in digits)
    return _SPACE + _SPACE + _SPACE + bits + _LINE


#: Shortest constant run built rather than pushed: ``2**64`` by squaring
#: costs about 60 characters against 64 binary digits.
_LEAST_RUN = 64


def _power(length: int) -> str:
    """Return the push of ``2**length``, squaring a two once a binary digit."""
    parts = [_push(2)]
    for digit in f"{length:b}"[1:]:
        parts += [_DUP, _MUL]
        if digit == "1":
            parts += [_push(2), _MUL]
    return "".join(parts)


def _folded_push(bits: str) -> str | None:
    """Push the integer whose bit ``r`` is ``bits[r]``, constant runs computed.

    Rows run from the top by Horner's rule: a dense stretch shifts by its
    length and adds its literal, a zero run shifts by ``2**L``, and a one run
    maps ``x`` to ``(x + 1) 2**L - 1``; a one run at the top is just ``-1``.  None
    when no run is 64 rows long.
    """
    runs = constant_spans(bits, _LEAST_RUN)
    # Cap folded runs at n so K stays O(n^2) instead of O(T/64).
    if not runs or len(runs) > len(bits).bit_length() - 1:
        return None
    parts: list[str] = []
    done = len(bits)
    for start, stop, bit in [*reversed(runs), (0, 0, "0")]:
        # A block outside every run is not constant, so no stretch is zero.
        if stretch := bits[stop:done]:
            value = int(stretch[::-1], 2)
            if parts:
                parts += [_power(len(stretch)), _MUL, _push(value), _ADD]
            else:
                parts.append(_push(value))
        if stop > start and not parts and bit == "1":
            if stop == len(bits):
                # Floored division reads -1's bits as ones all the way up.
                parts.append(_PUSH_MINUS_ONE)
            else:
                # Under a zero top nothing is pushed yet: 0 maps to 2**L - 1.
                parts += [_power(stop - start), _push(1), _SUB]
        elif stop > start and parts:
            if bit == "1":
                parts += [_push(1), _ADD]
            parts += [_power(stop - start), _MUL]
            if bit == "1":
                parts += [_push(1), _SUB]
        done = start
    return "".join(parts)


_PUSH_MINUS_ONE = _SPACE + _SPACE + _TAB + _TAB + _LINE


def _mark(label: str) -> str:
    return _LINE + _SPACE + _SPACE + label + _LINE


def whitespace(truth_table: str) -> str:
    """Build a Whitespace program printing ``truth_table[row]`` for the inputs.

    A read uses the squared power as its heap address, then multiplies that
    power by 1+x. Final line feeds are command tokens and must be preserved.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    projected = read_at(truth_table, essential, n)
    # Symmetric on the essential inputs: an ignored one reads at weight 0.
    outputs = counted_outputs(projected, len(essential))
    indexed = outputs if outputs is not None else projected
    if not essential:
        table = int(indexed[::-1], 2)
        parts = [_push(table), *[_DUP, _READ_NUM] * n, _OUT_NUM, _END]
        return "".join(parts)
    best = _lookup(indexed, n, essential, 0, counted=outputs is not None)
    if outputs is None:
        lookup = input_weights(truth_table, n, essential=essential)
        for summed in signed_sums(lookup):
            best = min(best, _classed(summed.weights, summed.outputs), key=len)
    best = min([best, *_walks(projected, n, essential)], key=len)
    for tables in split_chains(truth_table, n):
        chain = [_stages(table, len(table).bit_length() - 1) for table in tables]
        best = min(best, _split(chain), key=len)
    if n >= 7 and outputs is None:
        for mask, _ in background_prefixes(indexed):
            shifted = "".join(indexed[row ^ mask] for row in range(len(indexed)))
            best = min(
                best, _lookup(shifted, n, essential, mask, counted=False), key=len
            )
    return best


#: Reads an input into heap -1 and pushes it.
_READ_VALUE = _PUSH_MINUS_ONE + _READ_NUM + _PUSH_MINUS_ONE + _RETRIEVE

#: Prints the bit of half the state's address, and halts.
_SHOW_STATE = _push(2) + _DIV + _push(2) + _MOD + _OUT_NUM + _END


def _copy(depth: int) -> str:
    """Copy the value ``depth`` below the top onto it."""
    return _SPACE + _TAB + _push(depth)[1:]


type _Stage = tuple[str, list[str]]


def _stages(table: str, n: int) -> list[_Stage]:
    """Return a table integer and what each read multiplies the power by."""
    lookup = input_weights(table, n)
    indexes = [(summed.weights, summed.outputs) for summed in signed_sums(lookup)]
    stages = []
    for weights, answers in [((), lookup.table), *indexes]:
        literal = _push(int(answers[::-1], 2))
        folded = _folded_push(answers)
        if folded is not None and len(folded) < len(literal):
            literal = folded
        square = "" if weights else _DUP + _MUL
        steps = [
            square + _DUP + _READ_NUM + _scaled(weight if weights else 1)
            if weight
            else _push(0) + _READ_NUM
            for weight in weights or lookup.weights
        ]
        stages.append((literal, steps))
    return stages


def _split(chain: list[list[_Stage]]) -> str:
    """Store each table's bit where the next reads its first input, at heap 1.

    A step two reads share is a subroutine
    (:func:`~esolangs.generation.projection.split_chains`).  Three or more
    tables take their cheapest stage each, two the cheapest pair.
    """
    if len(chain) > 2:
        price = lambda stage: len(stage[0]) + sum(map(len, stage[1]))  # noqa: E731
        chain = [[min(stages, key=price)] for stages in chain]
    programs = []
    for picked in product(*chain):
        steps = picked[0][1] + [step for _, later in picked[1:] for step in later[1:]]
        shared = [
            step
            for step in dict.fromkeys(steps)
            if step.startswith(_DUP) and steps.count(step) >= 2
        ]
        calls = {step: _SPACE * rank + _LINE for rank, step in enumerate(shared)}
        parts = []
        for at, (literal, own) in enumerate(picked):
            answer = [_DIV + _push(2) + _MOD, _STORE]
            if at == len(picked) - 1:
                answer[1] = _OUT_NUM + _END
            # A later table's power is 1: its opening square and address go.
            opening = [_push(1), own[0].split(_READ_NUM, 1)[1]] if at else []
            # The first two pushes are the answer's address and the power.
            parts += [_push(1)] if at < len(picked) - 1 else []
            parts += [literal, *([] if at else [_push(1)]), *opening]
            parts += [
                _LINE + _SPACE + _TAB + calls[step] if step in calls else step
                for step in own[at > 0 :]
            ]
            parts += answer
        for step, label in calls.items():
            parts += [_LINE + _SPACE + _SPACE + label, step, _RETURN]
        programs.append("".join(parts))
    return min(programs, key=len)


def _lookup(
    indexed: str, n: int, essential: list[int], mask: int, *, counted: bool
) -> str:
    # A counted index advances by x; a positional index doubles before advancing.
    square = "" if counted else _DUP + _MUL
    read = square + _DUP + _READ_NUM + _DUP + _RETRIEVE
    step = read + _push(1) + _ADD + _MUL
    flipped = read + _push(2) + _SWAP + _SUB + _MUL
    # [ablations.power_subroutine_20261102]: one occurrence is inline;
    # sharing m occurrences saves 29m-40 chars, positive exactly at m >= 2.
    shared = len(essential) >= 2
    literal = _push(int(indexed[::-1], 2))
    if (folded := _folded_push(indexed)) is not None and len(folded) < len(literal):
        literal = folded
    parts = [literal, _push(1)]
    weights = {i: 1 << (len(essential) - 1 - rank) for rank, i in enumerate(essential)}
    for i in range(n):
        weight = weights.get(i, 0)
        if weight & mask:
            parts.append(flipped)
        elif weight:
            parts.append(_CALL if shared else step)
        else:
            parts += [_push(0), _READ_NUM]
    parts += [_DIV, _push(2), _MOD, _OUT_NUM, _END]
    if shared and mask != (1 << len(essential)) - 1:
        parts += [_mark(""), step, _RETURN]
    return "".join(parts)


def _walks(projected: str, n: int, essential: list[int]) -> Iterator[str]:
    """Yield walks from the first input, from the last, and of a half's in step.

    A walk's machine keeps its moves in the heap (:func:`_moves`).  The first
    adds an input to the state as it is read, into heap -1.
    """
    step = _READ_VALUE + _ADD + _RETRIEVE
    count = len(essential)
    if found := machine(projected):
        moves, start = _moves(found)
        shared = count >= 2
        reads = _reads(n, essential, [_CALL if shared else step] * count)
        called = _mark("") + step + _RETURN if shared else ""
        yield moves + start + reads + _SHOW_STATE + called
    if count < 2:
        return
    # The others read values onto the stack, by a subroutine.
    value = _mark("") + _READ_VALUE + _RETURN
    held = list(range(count))
    if found := machine(read_at(projected, held[::-1], count)):
        moves, start = _moves(found)
        reads = _reads(n, essential, [_CALL] * count)
        yield moves + reads + start + (_ADD + _RETRIEVE) * count + _SHOW_STATE + value
    half = count // 2
    order = [at for place in range(half) for at in (place, place + half)]
    order += held[2 * half :]
    if half > 1 and (found := machine(read_at(projected, order, count))):
        moves, start = _moves(found)
        # A pair leaves the state it starts from on the stack, so the first
        # half's next value is always as deep.
        pair = _DUP + _copy(half + 1) + _ADD + _RETRIEVE
        pair += _CALL + _ADD + _RETRIEVE + _RETURN
        calls = [_CALL] * half + [_LINE + _SPACE + _TAB + _SPACE + _LINE] * half
        calls[half] = start + calls[half]
        calls += [_CALL + _ADD + _RETRIEVE] * (count % 2)
        reads = _reads(n, essential, calls)
        yield moves + reads + _SHOW_STATE + _mark(_SPACE) + pair + value


def _reads(n: int, essential: list[int], steps: list[str]) -> str:
    """Return the steps, an essential input each, and drop the other inputs."""
    step = iter(steps)
    ignored = _PUSH_MINUS_ONE + _READ_NUM
    return "".join(next(step) if i in essential else ignored for i in range(n))


def _moves(found: Machine) -> tuple[str, str]:
    """Return the text that stores a machine's moves, and its start state's push.

    A state is an even address: its cell holds its move on 0 and the next its
    move on 1.  Half the address is odd where the state answers 1.  An unset
    cell is 0, so a move to state 0, the likeliest that may be even, is not
    stored.
    """
    moves = [to for row in found.moves for to in row]
    ranked = sorted(range(len(found.answers)), key=lambda state: -moves.count(state))
    free = {False: iter(range(0, 4 * STATES, 4)), True: iter(range(2, 4 * STATES, 4))}
    place = {}
    taken = 0
    for state in ranked:
        answer = found.answers[state]
        if answer is None:
            # Either parity will do: the one with fewer states so far.
            answer = taken > 0
        taken += -1 if answer else 1
        place[state] = next(free[answer])
    parts = [
        _push(place[state] + bit) + _push(place[to]) + _STORE
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None and place[to]
    ]
    return "".join(parts), _push(place[found.start])


def _classed(weights: tuple[int, ...], answers: str) -> str:
    """Index ``answers`` by a count a class of interchangeable inputs.

    An input of weight w multiplies the power by ``1 + (2**w - 1) x``, so
    the power ends at two to the weighted count.  A negative one multiplies
    it by ``2**w`` on a 0.  A weight read twice is a
    subroutine, labelled by its rank in spaces.
    """
    literal = _push(int(answers[::-1], 2))
    if (folded := _folded_push(answers)) is not None and len(folded) < len(literal):
        literal = folded
    steps = {
        weight: _DUP + _READ_NUM + _scaled(weight)
        for weight in sorted(set(weights) - {0})
    }
    shared = [weight for weight in steps if weights.count(weight) >= 2]
    labels = {weight: _SPACE * rank for rank, weight in enumerate(shared)}
    parts = [literal, _push(1)]
    for weight in weights:
        if weight in labels:
            parts.append(_LINE + _SPACE + _TAB + labels[weight] + _LINE)
        else:
            parts.append(steps[weight] if weight else _push(0) + _READ_NUM)
    parts += [_DIV, _push(2), _MOD, _OUT_NUM, _END]
    for weight, label in labels.items():
        parts += [_mark(label), steps[weight], _RETURN]
    return "".join(parts)


def _scaled(weight: int) -> str:
    """Multiply the power by the one the input stored at it stands for."""
    power = 1 << abs(weight)
    scale = _push(power - 1) + _MUL if power > 2 else ""
    add = _push(1) + _ADD if weight > 0 else _push(power) + _SWAP + _SUB
    return _DUP + _RETRIEVE + scale + add + _MUL


def whitespace_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return whitespace(request.table)
