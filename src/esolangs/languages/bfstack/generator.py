"""BFStack Boolean program generator: a byte that counts down a ladder of entries.

The inputs' weights add up in a byte from zero.  The decoder tests before each
decrement and applies the differences between entries while unwinding, so the cell
below ends on the entry at that index (:func:`_chosen`).  Inputs before the last eight
branch instead, and their arms rejoin.

An entry is an answer, where the inputs' own place values or a few weighted sums index
the table.  Or the program pushes a code for each two rows and each input pops its
weight in codes, the first inputs by whole groups, so the row's code is on top: its
place in a turn of the cycle 0011 less 1 or 2, to which the last input adds its own
(:func:`_popped`).  A table that few states answer is one loop that reads each input,
the state in the cell on top (:func:`_walk`; n=12 two adjacent ones: 180 chars,
2026-12-26).  The first inputs may share one read in a loop over a tree of
codes, a 1 popping a subtree and its header (:func:`_shared`; n=10 random 1847: 1,800 to
1,625 chars, 2026-12-27).  The leaf inputs may join that loop, and one two-way test
turns the code on top into the answer (:func:`_answered`; 1,625 to 1,396 chars,
2026-12-28).

Size:
    O(T) chars; parity and and are linear in n. n=10 parity: 161 chars,
    n=10 and: 163 chars, n=10 random 1847: 1,396 chars.
    Constants: n + 50 + b chars and commands, b the answer.

Decisions:
    A code is signed, so cells must wrap or be signed.  Two random rows cost 2
    chars, a push and a step on average; a code may be 0, as the decoder adds 3 to
    the cell it finds.  The four turns and two offsets put each pair at code 0
    twice, and the shortest of the eight ships.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Reads one input as the 0 or 1 on top.
_READ = "," + "-" * _ASCII_ZERO
#: The values a cell holds, and the inputs whose place values index that many.
_BYTE = 256
_BLOCK_INPUTS = 8
#: The four turns of the de Bruijn cycle 0011, unrolled: each holds every pattern of
#: two rows at one of the places 0 to 3.
_CYCLE = de_bruijn(2)[:-1]
_CYCLES = tuple(_CYCLE[at:] + _CYCLE[: at + 1] for at in range(4))
#: Whether the leaf inputs share the loop's read too (:func:`_looped`): both race.
_LEAVES_LOOPED = (False, True)


def bfstack(truth_table: str) -> str:
    """Build a BFStack program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + _answer(bit) + "."
    built: list[str | None] = []
    shared: list[str | None] = []
    for kept in readings(truth_table, n):
        lookup = input_weights(truth_table, n, essential=kept)
        built += [
            _summed(each.weights, each.table)
            for each in signed_lookups(lookup)
            if len(each.table) <= 1 << _BLOCK_INPUTS
        ]
        built += _summed(*lookup), _popped(*lookup), _walk(truth_table, kept, n)
        shared.append(_shared(*lookup))
    # Listed last, a shared read wins only by being shorter.
    return min(filter(None, built + shared), key=len)


def _answer(bit: str) -> str:
    """Push the digit ``bit``."""
    return ">" + "+" * (_ASCII_ZERO + int(bit))


def _index(weights: Sequence[int]) -> str:
    """Add each input's weight to the cell on top; a weight of 0 only reads."""
    return "".join(
        f"{_READ}[<{('-' if weight < 0 else '+') * abs(weight)}>]<" if weight else ",<"
        for weight in weights
    )


def _decoder(values: Sequence[int]) -> str:
    """Add ``values[index] - values[0]`` to the cell under the index on top.

    Index i enters i opens, and the next one is skipped on its zero.
    """
    unwinds = ""
    for low, high in pairwise(values):
        step = ("+" if high > low else "-") * abs(high - low)
        unwinds = (f"<{step}>]" if step else "]") + unwinds
    return "[-" * (len(values) - 1) + unwinds


def _chosen(weights: Sequence[int], values: Sequence[int]) -> str:
    """Add the entry of ``values`` at the inputs' summed ``weights`` to the top."""
    if not any(weights):
        return "+" * values[0] + ",<" * len(weights)
    if len(values) <= 1 << _BLOCK_INPUTS:
        # A negative weight is taken off an index that starts at their sum.
        taken = -sum(weight for weight in weights if weight < 0)
        index = "+" * taken + _index(weights)
        return f"{'+' * values[0]}>{index}{_decoder(values)}<"
    first, *rest = weights
    if not first:
        return ",<" + _chosen(rest, values)
    # The one arm clears the flag under the input.  Both arms pop down to the
    # cell and end one over it.
    one, zero = _chosen(rest, values[first:]), _chosen(rest, values[:first])
    return f">+{_READ}[<-<{one}>>]<[<{zero}>]<"


def _summed(weights: Sequence[int], table: str) -> str:
    """Return the lookup of one answer an entry."""
    return _answer("0") + _chosen(weights, [*map(int, table)]) + "."


def _group_inputs(codes: int) -> int:
    """How many inputs pick a group: its pop costs 8 characters, its marker 3."""
    return max(0, codes.bit_length() - 3) // 2


def _popped(weights: Sequence[int], table: str) -> str | None:
    """Return the shortest pushes of a code for each two rows, or None for one input.

    The candidates are the eight pairs of a string in ``_CYCLES`` and an offset 1 or 2.
    """
    if len(table) < 4:
        return None
    candidates = (
        _coded(weights, table, cycle, offset) for cycle in _CYCLES for offset in (1, 2)
    )
    return min(candidates, key=len)


def _coded(weights: Sequence[int], table: str, cycle: str, offset: int) -> str:
    """Return the pushes of a code for each two rows, read by ``cycle`` less ``offset``.

    The first code is pushed last, and a 1 pops its weight in codes, so the row's
    code ends on top.  It is a place in ``cycle`` less ``offset``, to which the last
    input the table reads adds its own; the decoder adds ``offset`` back.

    A marker of -2 for offset 1, else 2, stands under each group of codes but the
    last, so the first inputs pop a group by taking it off each code up to the marker,
    ``++[<++]<``.  The codes run from ``-offset`` to ``3 - offset``, so none of them
    is left 0.
    """
    marker = -2 if offset == 1 else 2
    group = len(table) >> _group_inputs(len(table) // 2)
    pushes = ""
    for row in reversed(range(0, len(table), 2)):
        if (row + 2) % group == 0 and row + 2 < len(table):
            pushes += ">" + _signed(marker)
        block = table[row : row + 2]
        pushes += ">" + _signed(cycle.index(block) - offset)
    taken = _signed(-marker)
    reads = ""
    for weight in weights:
        if weight < 2:
            reads += _index([weight])
        else:
            groups, rows = divmod(weight, group)
            pop = f"{taken}[<{taken}]<" * groups
            reads += f"{_READ}[<{pop}{'<' * (rows // 2)}>]<"
    return f">{pushes}{reads}{_answered(cycle, offset)}"


def _answered(cycle: str, offset: int) -> str:
    """Turn the place on top, less ``offset``, into its bit of ``cycle`` and print it.

    The bit ``cycle`` holds twice stands at two places in a row, k and k + 1, so a
    place less k of 0 or 1 is that bit and any other the other bit.  ``[-[`` passes
    over 0 and 1; any other value enters the arm that pops it and the cell under it
    and leaves the other bit under -3 and a 0.  Then ``<+++`` brings that -3 to 0,
    so the second arm is skipped; or it finds the cell under the place, a code, a
    marker, a header or the 0 at the bottom, which 3 more never makes 0, so the
    second arm pops it and leaves the bit held twice.
    """
    twice = "1" if cycle.count("1") == 2 else "0"
    other = "+" * (twice == "0")
    held = "+" * (twice == "1")
    place = _signed(offset - cycle.index(twice))
    return f"{place}[-[<<>{other}>--->]]<+++[<>{held}>]<{'+' * _ASCII_ZERO}."


def _shared(weights: Sequence[int], table: str) -> str | None:
    """Return the shortest program whose first inputs share one read, if any.

    The candidates are the first 1 to n - 1 inputs, a header shift 1, 0, -1 or -2, and
    the eight pairs of a string in ``_CYCLES`` and an offset 1 or 2.  The weights not 0
    must be the place values of the inputs they index, and no ignored input may come
    between the inputs that share the read.
    """
    real = [weight for weight in weights if weight]
    if len(real) < 2 or real != [1 << (len(real) - 1 - at) for at in range(len(real))]:
        return None
    lead = next(at for at, weight in enumerate(weights) if weight)
    candidates = (
        _looped(weights, table, cycle, offset, first, shift, leaves=leaves)
        for cycle in _CYCLES
        for offset in (1, 2)
        for first in range(1, len(real))
        if all(weights[lead : lead + first])
        for shift in (1, 0, -1, -2)
        for leaves in _LEAVES_LOOPED
    )
    return min(filter(None, candidates), key=len)


def _looped(
    weights: Sequence[int],
    table: str,
    cycle: str,
    offset: int,
    first: int,
    shift: int,
    *,
    leaves: bool,
) -> str | None:
    """Return the pushes of a tree of codes whose ``first`` inputs share one read.

    Over a pass value t, starting at ``first``, the stack holds S(first), where S(g) is
    S(g - 1) for a 0, a header g - ``shift``, then S(g - 1) for a 1, and S(0) a leaf's
    two-row codes as :func:`_coded` pushes them.  A pass reads an input.  A 0 drops the
    flag and decrements t.  A 1 climbs a ladder on t whose close for each level q pops
    one S(q - 2) and the header after it, by a run of ``<`` or a search for the
    header's value, whichever is shorter, so the closes add up to S(t - 1) and its
    header; it lands on the header t - 1, which the common decrement turns into the
    next t.  A t of 0 ends the loop over the leaf, whose inputs are read one by one.
    The ignored inputs before the loop are read and dropped first.

    With ``leaves``, the m leaf inputs, up to the last one the table reads, join the
    loop instead, t starting at ``first`` + m.  The last tree close adds m to its
    header and leaves -s under a 0, s 2 for offset 1, else -2, which no code is
    minus.  A leaf close t first adds s: on -s it is 0, so the close is skipped; on
    a code it is not, so the close pops 2 ** (t - 2) codes, leaves t under a 0 and
    turns that 0 to -s for the closes after it; the close for t = 1 adds the
    input's 1 and leaves 1.  An ignored input's close takes s back off the code
    in place of the pops; those after the last leaf input are read and dropped
    after the loop.
    """
    lead = next(at for at, weight in enumerate(weights) if weight)
    rest = [*weights[lead + first :]]
    looped = 0
    if leaves:
        while rest and not rest[-1]:
            rest.pop()
        if not rest:
            return None
        looped = len(rest)
    leaf = len(table) >> first
    tree: list[int] = []
    for at in range(1 << first):
        rows = table[at * leaf : (at + 1) * leaf]
        tree += [cycle.index(rows[row : row + 2]) - offset for row in range(0, leaf, 2)]
        # Between leaves, the header of the level their indices last differ at.
        if at + 1 < 1 << first:
            level = (at ^ (at + 1)).bit_length()
            tree.append(level - shift)
    count = first + looped
    pushes = "".join(">" + _signed(value) for value in reversed([count, *tree]))
    # Codes in S(q - 1): a close q pops the difference from S(q - 2) to it.
    sizes = [leaf // 2]
    for _ in range(first):
        sizes.append(2 * sizes[-1] + 1)
    codes = range(-offset, 4 - offset)
    sentinel = 2 if offset == 1 else -2
    closes = ""
    for q in range(first, 0, -1):
        header = q - 1 - shift
        run = sizes[0] if q == 1 else sizes[q - 1] - sizes[q - 2]
        pop = "<" * run
        if q >= 2 and header != 0 and header not in codes:
            taken = _signed(-header)
            pop = min(pop, f"{taken}[<{taken}]<", key=len)
        if q == 1 and looped:
            closes += f"<{pop}{_signed(shift + looped)}>{_signed(-sentinel)}>]"
        else:
            closes += f"<{pop}{_signed(shift) if q == 1 else ''}>]"
    added, back = _signed(sentinel), _signed(-sentinel)
    for t in range(looped, 1, -1):
        weight = rest[looped - t]
        pop = "<" * (weight // 2) if weight else back
        closes += f"<{added}[{pop}>{'+' * t}>]{back}>]"
    if looped:
        closes += f"<{added}[{_signed(1 - sentinel)}>+>]]"
    loop = f"[{_READ}[<{'[-' * count}{closes}]<-]<"
    if looped:
        reads = ",<" * (len(weights) - lead - first - looped)
    else:
        reads = "".join(
            _index([weight]) if weight < 2 else f"{_READ}[<{'<' * (weight // 2)}>]<"
            for weight in weights[lead + first :]
        )
    return f"{',<' * lead}>{pushes}{loop}{reads}{_answered(cycle, offset)}"


def _signed(value: int) -> str:
    """Add ``value`` to the cell on top."""
    return ("+" if value > 0 else "-") * abs(value)


def _walk(table: str, kept: list[int], n: int) -> str | None:
    """Return the loop over the inputs of a machine that answers the table, if any.

    With ``S`` states the stack is, bottom first, the other answer less the first
    state's, three 0s, ``-S``, a 0 an input after the first, and ``S`` plus the
    start state.  A pass drops its flag and opens ``S`` levels on the cell under it.
    A state plus ``S`` reaches the core, which reads an input and adds the next state
    plus ``S`` to the cell below.  The ``-S`` leaves the last state bare: the levels
    close early and add its answer to the 0 below.  Left 0, that ends the loop over
    the one answer; else one more pass ends it over the other.

    The ignored inputs around the others are read and dropped.  One between them has
    a cell two states' ranges up, where either bit keeps the state.
    """
    first, last = kept[0], kept[-1]
    ignored = last - first >= len(kept)
    if (found := machine(read_at(table, kept, n))) is None:
        return None
    states = len(found.answers)
    if states * (4 if ignored else 2) > _BYTE:
        return None
    # A move no row makes may go anywhere.
    values = [to or 0 for half in found.moves for to in half]
    values += [*range(states)] * 2 * ignored
    cells = [2 * states * (at not in kept) for at in range(last, first, -1)]
    answers = [bool(answer) for answer in found.answers]
    closes = "]"
    for low, high in reversed([*pairwise(answers)]):
        closes += (f"<{'+' if high else '-'}>" if low != high else "") + "]"
    # The closes move the flag too, and must leave it set.
    flag = "+" if answers[0] == answers[-1] else ""
    return (
        ",<" * first
        + f">{'-' if answers[0] else '+'}>>>>{'-' * states}"
        + "".join(f">{'+' * cell}" for cell in cells)
        + f">{'+' * (states + found.start)}>+[<{'[-' * states}"
        + f"{_READ}[<{'+' * states}>]<{_decoder(values)}"
        + f"<{'+' * (states + values[0])}>{flag}>{closes}"
        + f"<]{',<' * (n - 1 - last)}<{'+' * (_ASCII_ZERO + answers[0])}."
    )


def bfstack_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bfstack(request.table)
