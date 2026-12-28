"""Nandypants Boolean program generator: a stepped row of answers, or shared words.

Tape a holds the answers and each set input steps the pointer by its weight
(:func:`_summed`): the row's, or a sum's a few of which decide the table.  From
five inputs a banked layout keeps the input bits on tape b, and a row of ones
on tape a, scanned in from its end, dispatches to a shared suffix word by odd
label (:func:`esolangs.languages.nandypants._banks.bank_lookup`); from eight,
one marker cell stepped over empty ones races it
(:func:`esolangs.languages.nandypants._banks.marker_lookup`).  A table that few
states answer (:mod:`esolangs.generation.machine`) loops a block a state under
a counter of the inputs (:func:`_walk`), built where shorter by one toggling
loop; n=12 two adjacent ones: 103 chars (2026-12-28).  A constant table may
just read its inputs and print.

Where the sums' answers change once, or differ at one sum only, a row of ones
the pointer freezes on past the change replaces the answers
(:func:`_saturated`): the inputs' weights take one sign, or one and then the
other with one shift between, and the row may be built by one toggling loop
back to a marker; n=12 majority, greater and palindrome are 175, 345 and 354
chars.  :func:`_truncated` drops the sums past the last answer change.  The
banks and the walk end both printers in one shared seven-bit tail.

Size:
    About 5.5T characters as a row, Theta(T) in banks; n=4 parity: 72
    chars. n=10 random 1847: 1,008 chars, n=12 random: 3,207 chars.

Decisions:
    A space separates adjacent labels, since any digit run is one number.
"""

from itertools import count

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nandypants._banks import (
    ONE,
    TAIL,
    ZERO,
    bank_lookup,
    marker_lookup,
)
from esolangs.runtime._program import Program

#: A row of ones may be stepped in two phases, one sign of weight each.
_TWO_PHASES = True
#: A row of ones may answer one sum alone, by peeking past its edge.
_PULSE = True
#: A row of ones may be built by one toggling loop back to a marker.
_FILL_LOOP = True
#: The walk's counter may be built by the same loop.
_WALK_FILL = True


def nandypants(truth_table: str) -> str:
    """Build a Nandypants program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    lookup = WeightedLookup(*input_weights(truth_table, n, essential=used))
    # More steps than this would pass the ledger's sqrt T commands.
    sums = [
        each
        for each in signed_sums(lookup)
        if len(each.outputs) ** 2 <= 6 * len(truth_table)
    ]
    row = SignedSum(lookup.weights, 0, lookup.table)
    others = [_walk(truth_table, n), _banked(truth_table, n, used)]
    if (bit := constant_output(truth_table)) is not None:
        others.append("/" * 8 * n + "v" + (f"^{ONE}" if bit == "1" else ZERO[1:]))
    # Last, so a tie keeps the row-of-ones banks.
    others.append(_marker(truth_table, n, used))
    programs = [_summed(each) for each in (row, *sums)]
    programs += [p for each in (row, *sums) if (p := _truncated(each))]
    programs += [p for each in (row, *sums) if (p := _saturated(each))]
    return min([*programs, *(each for each in others if each)], key=len)


def _banked(table: str, n: int, used: list[int]) -> str | None:
    return bank_lookup(read_at(table, used, n), used, n) if len(used) >= 5 else None


def _marker(table: str, n: int, used: list[int]) -> str | None:
    """Race the marker banks over the inputs read and, where some are ignored, all.

    Counting an ignored input can reach a suffix-2 shape the others miss.
    """
    every = list(range(n))
    found = [
        marker_lookup(read_at(table, inputs, n), inputs, n)
        for inputs in ([used] if used == every else [used, every])
        if len(inputs) >= 5
    ]
    return min((each for each in found if each), key=len, default=None)


def _summed(counted: SignedSum) -> str:
    """Step tape a by each set input's weight, from the cell at sum 0.

    Tape a alternates a 1 with the answers, built leftward from cell 0, so the
    pointer starts under sum 0 and rests on a 1: ``/ L`` jumps over the step
    when the bit is 0.  The answer is the cell after the sum's; the 1 after that
    prints the byte's other bits, toggled against ``b`` set to 1.
    """
    build = "^" + "".join(
        "{^{^" if bit == "1" else "{{^" for bit in counted.outputs[::-1]
    )
    reads = "}}" * -counted.low
    for i, weight in enumerate(counted.weights):
        if weight:
            steps = ("}}" if weight > 0 else "{{") * abs(weight)
            reads += f"/{2 * i + 3}{steps}{2 * i + 3}///////"
        else:
            reads += "////////"
    return build + reads + r"}\}v^\\\^\\^\\"


def _truncated(counted: SignedSum) -> str | None:
    """:func:`_summed` without the sums past the last answer change, if any.

    The last phase (the longest run of same-signed weights at the end) moves
    one way only, so once it passes the last sum whose answer differs from the
    answers beyond, it stays past it.  Those cells are left 0: a pointer that
    lands there freezes (0 NAND b = 1, every skip fires) and peeks a 0.  A
    tail of 1s stores the answers negated.  The printer starts from a fresh
    b cell, as the frozen pointer leaves a unknown.
    """
    weights, low, outs = counted
    high = low + len(outs) - 1
    nonzero = [w for w in weights if w]
    if not nonzero:
        return None
    up = nonzero[-1] > 0
    k = len(nonzero)
    while k and (nonzero[k - 1] > 0) == up:
        k -= 1
    earlier = nonzero[:k]
    if up:
        tail = outs[-1]
        differs = [low + j for j, bit in enumerate(outs) if bit != tail]
        if not differs:
            return None
        lo = low
        hi = max(differs[-1], sum(w for w in earlier if w > 0), 0)
    else:
        tail = outs[0]
        differs = [low + j for j, bit in enumerate(outs) if bit != tail]
        if not differs:
            return None
        lo = min(differs[0], -sum(-w for w in earlier if w < 0), 0)
        hi = high
    if (lo, hi) == (low, high):
        return None
    kept = outs[lo - low : hi - low + 1]
    if tail == "1":
        kept = kept.translate(str.maketrans("01", "10"))
    build = "".join(
        ("{" if j else "") + ("^" if bit == "1" else "") + "{^"
        for j, bit in enumerate(kept[::-1])
    )
    reads = "}}" * -lo
    labels = count(1, 2)
    for weight in weights:
        if weight:
            steps = ("}}" if weight > 0 else "{{") * abs(weight)
            label = next(labels)
            reads += f"/{label}{steps}{label}///////"
        else:
            reads += "////////"
    head = "}\\<^v^" if tail == "0" else "}v^\\<^v^"
    return build + reads + head + TAIL


def _saturated(counted: SignedSum) -> str | None:
    """Step a row of ones that freezes the pointer once the answer is settled.

    Answers ``X^p Y^q`` over the sums (one change, at sum t), and the inputs'
    nonzero weights one sign, or one sign then the other (two phases).  Once
    the pointer meets a 0 every skip label fires (0 NAND b = 1), so it stays.
    The last phase moves one way only, so a pointer past the change stays past
    it: the cells on the near side of the change are 1, the rest 0.  The first
    phase moves the other way over ones only; one shift between the phases puts
    the change where the second needs it.  The last read leaves b = 0.
    """
    outs, low = counted.outputs, counted.low
    p = len(outs) - len(outs.lstrip(outs[0]))
    if p == len(outs):
        return None
    pulse = None  # X^p Y X^q: answer Y only on the edge cell (a 1, the next 0)
    if outs[p:] != outs[p] * (len(outs) - p):
        rest = outs[p + 1 :]
        if not _PULSE or not rest or rest != outs[0] * len(rest):
            return None
        pulse = outs[p]
    t = low + p  # the first sum answering Y
    nonzero = [i for i, w in enumerate(counted.weights) if w]
    signs = [counted.weights[i] > 0 for i in nonzero]
    change = [k for k in range(1, len(signs)) if signs[k] != signs[k - 1]]
    if len(change) > 1 or (change and not _TWO_PHASES):
        return None
    right = signs[-1]  # the last phase moves right
    first = change[0] if change else 0  # phase 2 starts at nonzero[first]
    m1 = sum(abs(counted.weights[i]) for i in nonzero[:first])
    # Phase 1's far end is never tested: the shift comes before the next read.
    reach = m1 - abs(counted.weights[nonzero[first - 1]]) if change else 0
    if pulse and right:
        t += 1  # the cells s <= E are 1
    if right:  # cells s < t are 1 at positions <= 0: position = s - (t - 1)
        shift = 1 - t
        lo, hi = (-max(reach, m1 + t - 1), 0) if change else (shift, 0)
        start = 0 if change else shift
        direct = outs[0] == "1"
    else:  # cells s >= t are 1 at positions >= 0: position = s - t
        shift = -t
        lo, hi = (0, max(reach, m1 - t)) if change else (0, shift)
        start = 0 if change else shift
        direct = outs[p] == "1"
    if lo > hi:
        return None
    width = hi - lo + 1

    def move(a: int, b: int) -> str:
        return ("}" if b > a else "{") * abs(b - a)

    builds = [
        "^" + "{^" * (width - 1) + move(lo, start),
        "^" + "}^" * (width - 1) + move(hi, start),
    ]
    if _FILL_LOOP:
        # A marker 1 just outside the row, one toggling loop back to it.
        builds += [
            "v^" + "}" * (width + 1) + "0{^0" + move(lo - 1, start),
            "v^" + "{" * (width + 1) + "0}^0" + move(hi + 1, start),
        ]
    reads = min(builds, key=len)
    labels = count(1, 2)
    for i, weight in enumerate(counted.weights):
        if change and i == nonzero[first]:
            reads += move(0, shift)
        if weight:
            label = next(labels)
            reads += f"/{label}{move(0, weight)}{label}///////"
        else:
            reads += "////////"
    # a = the cell, b = 0: print it, or its negation.
    head = "\\^v^" if direct else "v^\\<^v^"
    if pulse:
        # a = NAND(cell, NOT next cell): 0 only on the edge, then print it or not.
        ahead, back = ("}", "{") if right else ("{", "}")
        head = ahead + "vv" + back + "^" + ("<v^\\<^v^" if pulse == "1" else "\\<^v^")
    return reads + head + TAIL


def _walk(table: str, n: int) -> str | None:
    """Return the program looping a state machine's blocks, one a state, if any.

    Tape a holds n ones, a counter; b holds the bit read in cell 0, 1 in cell 1
    and the seven junk bits in cell 2.  A block steps the counter, prints its
    answer where it is out (odd label, taken on a = 0), else reads a byte and
    jumps: an odd label goes forward when b = 0, an even one back when b = 1,
    and ``v`` flips b.  A label pair ``2s+1``, ``2s+2`` heads state ``s``.
    """
    found = machine(table)
    if found is None:
        return None
    states = len(found.answers)
    done = [2 * states + 1, 2 * states + 3]
    end = 2 * states + 5
    # Junk at the head: a block reads the last byte's seven junk bits into
    # cell 0 first; the setup's odd 1 jumps past state 0's, as no byte is read.
    # The loop's n + 9 characters against 2n + 4: from six inputs.  A 1 at a(0),
    # then one loop sets a(n)..a(1) leftward, toggling under b(1) = 1, and stops
    # on that 1, which it clears; the blocks then step right.  Its n + 1 passes
    # add O(n) steps a row.
    fill = _WALK_FILL and n + 9 < 2 * n + 4
    text = (">v^" + "}" * (n + 1) + "0{^0<1 ") if fill else (">v<" + "}^" * n + "}1 ")
    for state, moves in enumerate(zip(*found.moves, strict=True)):
        heads = f"{2 * state + 1} {2 * state + 2}///////" if state else "2///////1"
        text += f"{heads}{'}' if fill else '{'}>{done[bool(found.answers[state])]}</"
        flipped = False
        for bit, move in enumerate(moves):
            to = move or 0  # A move no row makes may go anywhere.
            if flipped != (bit ^ (to <= state)):
                text += "v"
                flipped = not flipped
            text += f"{2 * to + (1 if to > state else 2)} "
    # The counter leaves a = 0 and b on the 1; each printer's last byte too.
    return f"{text}{done[1]}^\\^{end} {done[0]}\\{end}{TAIL}"


def nandypants_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return nandypants(request.table)
