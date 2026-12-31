"""SLOW ACV MAMMALIAN Boolean program generator: one jump into a table of toggles.

Array 0's sum names the row's slot.  ``DIGEST EXCRETE`` appends the sum,
doubling it, and ``ACCEPT`` at accumulator 48 appends the bit itself, so seven
inputs read most significant first and doubled once more spell twice their row.
Each input past those adds another array's sum, as often as it takes
(:mod:`._pools`), and one more pool's sum on every row ends array 0 on a nonzero
cell.  Rows land two slots apart, each past a SPRINT that does nothing there, so
a LEAPFROG resuming at its target answers as one resuming after it.  From its
slot on, a run turns the answer at each SEED, and SPRINT does nothing under a sum
past every length.  The tail prints 48 and the low bit of a head that is odd as
the SEEDs are (:func:`._sums.counted`).  The ring and one input turn the
accumulator between the sum and 0 at each DIGEST instead:
the tail sends 0 to an array whose head is the digit 1, all else to a 0.

A signed sum the table is a function of replaces the row: doubled where its
weights allow, else by the ring (:mod:`._ring`), which keeps the sum modulo 255.
Where few states read the inputs one at a time, one loop walks them
(:mod:`._walk`).

Size:
    O(T): six characters a slot on average, two slots a row, and 2.02 at most
    past eight inputs.  n=8 zero: 119 chars, n=8 parity: 621 chars, n=8 and:
    633 chars, n=10 random 1847: 22,411 chars, n=12 random 1847: 69,629 chars.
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
from esolangs.languages.slow_acv_mammalian._pools import (
    add_pooled,
    close_pools,
    open_pools,
)
from esolangs.languages.slow_acv_mammalian._ring import ringed
from esolangs.languages.slow_acv_mammalian._sums import (
    DOUBLE,
    Sum,
    WrappedError,
    answers,
    counted,
)
from esolangs.languages.slow_acv_mammalian._walk import walk
from esolangs.languages.slow_acv_mammalian.dialect import (
    ARRAYS,
    DEFAULT_DIALECT,
    MammalianDialect,
)
from esolangs.runtime._program import Program

__all__ = ["slow_acv_mammalian"]

#: Inputs the doubled sum spells: the seventh doubling appends under 255.
_LOW = 8


def slow_acv_mammalian(
    truth_table: str,
    *,
    leapfrog_resume: str = DEFAULT_DIALECT.leapfrog_resume,
) -> str:
    """Return the shortest of the doubled sum, the ring and the walk.

    Every one answers under both readings of LEAPFROG, so ``leapfrog_resume``
    is only checked.
    """
    MammalianDialect(leapfrog_resume)
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        return _constant_read(constant, n)
    programs: list[str | None] = []
    for used in readings(truth_table, n):
        projected = input_weights(truth_table, n, essential=used)
        programs.append(_doubled(projected))
        programs += [ringed(lookup) for lookup in signed_lookups(projected)]
        programs.append(_walked(truth_table, n, used))
        if (counted := symmetric_lookup(projected)) is not None:
            programs.append(_doubled(counted))
    return min(filter(None, programs), key=len)


def _counts_seeds(reads: int) -> bool:
    """Return whether a SEED turns the answer: heads keep its parity, and 48 is made."""
    return reads > 1


def _doubled(lookup: WeightedLookup) -> str | None:
    """Return the program that doubles its sum between reads, or None.

    Each weight is a power of two, and none is over the one before it.  Rows
    land two slots apart, past a SPRINT that does nothing there, so a LEAPFROG
    resuming at its target answers as one resuming after it.
    """
    weights, table = lookup
    reads = [i for i, weight in enumerate(weights) if weight]
    gaps = [i - before - 1 for before, i in pairwise([-1, *reads])]
    # Seven reads double into the sum, the last of them once more; the rest pool.
    count = sum(weights[i] >> _LOW - 1 > 0 for i in reads)
    low = [weights[i].bit_length() for i in reads[count:]]
    turns = [one - other for one, other in pairwise(low)]
    if count:
        # The pooled inputs follow the seven doubled ones.
        last = len(reads) - 1
        order = [*reversed(range(_LOW - 1, last + 1)), *range(_LOW - 1)]
        table = read_at(table, order, len(reads))
        turns.append(1)
    late = len(weights) - 1 - reads[-1]
    counts = _counts_seeds(len(reads))
    lead = raised = first = 0
    st = Sum(counts=counts)
    # The table has to start past the code: the sum doubles up to seven times
    # in all, then takes whole moduli, or a pool's sum so often.
    while not first or max(len(st.out) + 1, st.size) > first:
        if first and count:
            raised += 1 + (len(st.out) - first) // st.io
        elif first and lead < _LOW - 1 - low[0]:
            lead += 1
        elif first:
            raised += -((first - len(st.out) - 1) // st.io)
        st = Sum(counts=counts)
        try:
            if count:
                open_pools(st)
            else:
                _raise(st, raised * st.io)
                st.seed((1 - st.seeds) % st.cell)
                st.double(lead)
            _add_low(st, turns, [*gaps[: len(turns)], 0])
            adds: list[int] = []
            pooled = gaps[len(turns) :] if count else []
            for at, gap in enumerate(pooled, 1 - count):
                span = sum(adds, 1 << _LOW)
                adds.append(add_pooled(st, gap, span, -at, 0 if at else raised))
            if count:
                close_pools(st)
            st.go(0)
            if not count:
                st.discard(gaps[-1])
                st.out.append("ACCEPT")
                st.rest += ord("0")
                st.spread += 1
                st.size += 1
                st.double()
        except WrappedError:
            return None
        if not counts:
            # With array 0's head at 23 SPRINT stays there once the sum is 0.
            st.seed(st.head(0) // -ARRAYS * -ARRAYS - st.head(0))
        st.out += ["DIGEST", "LEAPFROG"]
        first = st.rest
    if counts:
        first -= _seed_the_jump(st, first - len(st.out) - 1)
    # Row 0's slot follows a SPRINT too.
    st.out += ["SEED"] * (first - len(st.out) - 1) + ["SPRINT"]
    slots = _slots(table, adds, count)
    return " ".join([*st.out, *(counted if counts else answers)(slots, late, st)])


def _seed_the_jump(st: Sum, fill: int) -> int:
    """Move half the fill's SEEDs in front of LEAPFROG; return how many moved.

    LEAPFROG lands at the accumulator less array 0's head, and the last DIGEST
    has fixed the accumulator, so each SEED there lands the jump a token earlier
    as the code grows by one.  Only where SEEDs count the answer: a slot that
    answers by DIGEST turns the accumulator by array 0's sum, which the moved
    SEEDs would raise past the one accumulated.  The head may not wrap.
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
        st.spread += 1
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


def _slots(table: str, adds: Sequence[int], count: int) -> list[str]:
    """Return the answers by slot.

    A row's slot is twice its doubled sum, past the pools it adds; an idle
    slot answers as the next row on.
    """
    low = len(table) >> count
    landed = {
        sum(add for at, add in enumerate(adds) if row // low >> at & 1)
        + 2 * (row % low): answer
        for row, answer in enumerate(table)
    }
    slots, following = [], table[-1]
    for slot in range(max(landed), -1, -1):
        following = landed.get(slot, following)
        slots.append(following)
    return slots[::-1]


def _walked(truth_table: str, n: int, used: list[int]) -> str | None:
    """Return the walk over the inputs from the first ``used`` one to the last."""
    first, end = min(used, default=0), max(used, default=0) + 1
    found = machine(read_at(truth_table, list(range(first, end)), n))
    if found is None:
        return None
    return walk(found, end - first, first, n - end)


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
        leapfrog_resume=request.options.text("leapfrog_resume"),
    )
