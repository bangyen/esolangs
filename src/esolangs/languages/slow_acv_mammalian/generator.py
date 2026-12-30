"""SLOW ACV MAMMALIAN Boolean program generator: one jump into a table of toggles.

Array 0's sum names the row's slot.  ``DIGEST EXCRETE`` appends the sum,
doubling it, and ``ACCEPT`` at accumulator 48 appends the bit itself, so eight
inputs read most significant first spell their row.  Each input past those adds
another array's sum, 254 at most, as often as it takes (:mod:`._pools`).
From its slot on, a run turns the answer at each SEED, and SPRINT does nothing
under a sum past every length.  The tail prints 48 and the low bit of a head that
is odd as the SEEDs are (:func:`._sums.counted`).  The ring, one input and a cell
modulus of 255 turn the accumulator between the sum and 0 at each DIGEST instead:
the tail sends 0 to an array whose head is the digit 1, all else to a 0.

A signed sum the table is a function of replaces the row: doubled where its
weights allow, else by the ring (:mod:`._ring`), which keeps the sum modulo 255.
Where few states read the inputs one at a time, one loop walks them
(:mod:`._walk`).  From ten to twelve inputs three jumps place the high inputs'
blocks instead, each one shared pool's sum on (:mod:`._dispatch`).

Size:
    O(T): six characters a slot on average, and 1.02 slots a row past eight
    inputs, 1.03 at most where the jumps place them.  n=8 zero: 119 chars, n=8 parity:
    426 chars, n=8 and: 442 chars, n=10 random 1847: 11,497 chars, n=12 random
    1847: 30,696 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    read_at,
    readings,
    signed_lookups,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.slow_acv_mammalian._dispatch import dispatched
from esolangs.languages.slow_acv_mammalian._pools import add_pooled, open_pools
from esolangs.languages.slow_acv_mammalian._ring import ringed
from esolangs.languages.slow_acv_mammalian._sums import DOUBLE, Sum, answers, counted
from esolangs.languages.slow_acv_mammalian._walk import walk
from esolangs.languages.slow_acv_mammalian.dialect import (
    ARRAYS,
    DEFAULT_MODULI,
    MammalianModuli,
)
from esolangs.runtime._program import Program

__all__ = ["slow_acv_mammalian"]

#: Inputs the doubled sum spells: the seventh doubling appends under 255.
_LOW = 8
#: Race the three-jump dispatch (:mod:`._dispatch`) against the others.
_DISPATCH = True


def slow_acv_mammalian(
    truth_table: str,
    *,
    cell_modulus: int = DEFAULT_MODULI.cell_modulus,
    io_modulus: int = DEFAULT_MODULI.io_modulus,
    leapfrog_resume: str = DEFAULT_MODULI.leapfrog_resume,
) -> str:
    """Return the shortest of the doubled sum, the ring, the walk and the dispatch."""
    moduli = MammalianModuli(cell_modulus, io_modulus, leapfrog_resume)
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        return _constant_read(constant, n)
    programs: list[str | None] = []
    for used in readings(truth_table, n):
        projected = input_weights(truth_table, n, essential=used)
        programs.append(_doubled(projected, moduli))
        programs += [ringed(lookup, moduli) for lookup in signed_lookups(projected)]
        programs.append(_walked(truth_table, n, used, moduli))
        if (counted := symmetric_lookup(projected)) is not None:
            programs.append(_doubled(counted, moduli))
    if _DISPATCH:
        programs.append(dispatched(truth_table, n, moduli))
    return min(filter(None, programs), key=len)


def _counts_seeds(moduli: MammalianModuli, reads: int) -> bool:
    """Return whether a SEED turns the answer: heads keep its parity, and 48 is made."""
    return moduli.cell_modulus % 2 == 0 and reads > 1


def _doubled(lookup: WeightedLookup, moduli: MammalianModuli) -> str:
    """Return the program that doubles its sum between reads.

    Each weight is a power of two, and none is over the one before it.
    """
    weights, table = lookup
    reads = [i for i, weight in enumerate(weights) if weight]
    gaps = [i - before - 1 for before, i in pairwise([-1, *reads])]
    count = sum(weights[i] >> _LOW > 0 for i in reads)
    low = [weights[i].bit_length() for i in reads[count:]]
    if count:
        # The sum doubles after seven reads, and the last one ends it.
        last = len(reads) - 1
        order = [*reversed(range(_LOW - 1, last)), *range(_LOW - 1), last]
        table = read_at(table, order, len(reads))
    turns = [one - other for one, other in pairwise(low)]
    late = len(weights) - 1 - reads[-1]
    counts = _counts_seeds(moduli, len(reads))
    lead = raised = first = 0
    st = Sum(moduli, counts=counts)
    # The table has to start past the code: the sum doubles up to seven times
    # in all, then takes whole moduli, or a pool's sum so often.
    while not first or max(len(st.out), st.size) > first:
        if first and count:
            raised += 1 + (len(st.out) - first) // st.io
        elif first and lead < _LOW - low[0]:
            lead += 1
        elif first:
            raised += -((first - len(st.out)) // st.io)
        st = Sum(moduli, counts=counts)
        if count:
            open_pools(st)
        else:
            _raise(st, raised * st.io)
            st.seed((1 - st.seeds) % st.cell)
            st.double(lead)
        _add_low(st, turns, [*gaps[: len(turns)], 0])
        adds: list[int] = []
        for at, gap in enumerate(gaps[len(turns) : -1], 1 - count):
            span = sum(adds, 1 << _LOW)
            adds.append(add_pooled(st, gap, span, -at, 0 if at else raised))
        st.go(0)
        st.discard(gaps[-1])
        st.out.append("ACCEPT")
        if not counts:
            # With array 0's head at 23 SPRINT stays there once the sum is 0.
            st.seed(st.head(0) // -ARRAYS * -ARRAYS - st.head(0))
        st.out += ["DIGEST", "LEAPFROG"]
        first = st.rest + ord("0") - (moduli.leapfrog_resume == "at")
    if counts:
        first -= _seed_the_jump(st, first - len(st.out))
    st.out += ["SEED"] * (first - len(st.out))
    slots = _slots(table, adds)
    return " ".join([*st.out, *(counted if counts else answers)(slots, late, st)])


def _seed_the_jump(st: Sum, fill: int) -> int:
    """Move half the fill's SEEDs in front of LEAPFROG; return how many moved.

    LEAPFROG lands at the accumulator less array 0's head, and the last DIGEST
    has fixed the accumulator, so each SEED there lands the jump a token earlier
    as the code grows by one.  Only where SEEDs count the answer: a slot that
    answers by DIGEST turns the accumulator by array 0's sum, which the moved
    SEEDs would raise past the one accumulated (at a cell modulus of 255 that is
    every doubled program, so this applies to cell modulus 256 alone).  The head
    may not wrap.
    """
    moved = min(fill // 2, st.cell - 1 - st.head(0))
    st.out[-1:-1] = ["SEED"] * moved
    st.seeds += moved
    return moved


def _add_low(st: Sum, turns: Sequence[int], gaps: Sequence[int]) -> None:
    """Append every bit but the last, doubling the sum so often after each."""
    masked = False
    # Ten hops on, array 11's sum, 12 doubled twice, is 48; eight on, array 2's,
    # 3 doubled four times.
    hops, doublings = (8, 4) if st.counts else (10, 2)
    st.discard(gaps[0])
    for at, (turn, gap) in enumerate(zip(turns, gaps[1:], strict=True)):
        if not masked:
            st.out += ["SPRINT"] * hops + [*DOUBLE] * doublings * (not at) + ["DIGEST"]
        st.out.append("ACCEPT")
        st.bits.add(st.size)
        st.size += 1
        masked = not turn and not gap and at < len(turns) - 1
        if not masked:
            last = st.counts and at == len(turns) - 1
            st.out += ["EXCRETE" if last else "DIGEST", *["SPRINT"] * (11 - hops)]
        st.double(turn)
        st.discard(gap)


def _raise(st: Sum, amount: int) -> None:
    """Append cells of ``amount`` in all, as few as the modulus allows."""
    while amount:
        value = (st.head(0) + st.rest) % st.io
        if value == amount or st.io - 3 <= value < amount:
            st.double()
            amount -= value
        else:
            st.seed()


def _slots(table: str, adds: Sequence[int]) -> list[str]:
    """Return the answers by sum, and any answer in an idle slot."""
    slots: list[str] = []
    for start in range(0, len(table), 1 << _LOW):
        begin = sum(add for at, add in enumerate(adds) if start >> _LOW + at & 1)
        slots += table[start] * (begin - len(slots))
        slots += table[start : start + (1 << _LOW)]
    return slots


def _walked(
    truth_table: str, n: int, used: list[int], moduli: MammalianModuli
) -> str | None:
    """Return the walk over the inputs from the first ``used`` one to the last."""
    if (moduli.cell_modulus, moduli.io_modulus) != (256, 255):
        return None
    first, end = min(used, default=0), max(used, default=0) + 1
    found = machine(read_at(truth_table, list(range(first, end)), n))
    if found is None:
        return None
    return walk(found, end - first, first, n - end, moduli.leapfrog_resume)


def _constant_read(bit: str, inputs: int) -> str:
    """Seed an untouched print head using 48=6*8 or 49=7*7, then drain inputs."""
    # [ablations.constant_table_audit_20261101]: no head wraps in either dialect.
    value = int(bit)
    array = 5 + value
    seeds = 3 - 2 * value
    return " ".join(
        [
            *["SEED"] * array,
            "SPRINT",
            *["SEED"] * seeds,
            *["ACCEPT"] * inputs,
            "DIGEST",
            "PRONOUNCE",
        ]
    )


def slow_acv_mammalian_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return slow_acv_mammalian(
        request.table,
        cell_modulus=request.options.integer("cell_modulus"),
        io_modulus=request.options.integer("io_modulus"),
        leapfrog_resume=request.options.text("leapfrog_resume"),
    )
