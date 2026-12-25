"""SLOW ACV MAMMALIAN Boolean program generator: one jump into a table of toggles.

Array 0's sum names the row's slot.  ``DIGEST EXCRETE`` appends the sum,
doubling it, and ``ACCEPT`` at accumulator 48 appends the bit itself, so eight
inputs read most significant first spell their row.  A doubled sum stays under
the I/O modulus, so an input before those adds a multiple of it (:func:`_add_high`).
From its slot on, a run turns the accumulator between the sum and 0 at each
DIGEST; SPRINT does nothing there.  The tail sends 0 to an array whose head is
the digit 1 and anything else to one whose head is 0.

A signed sum the table is a function of replaces the row: doubled where its
weights allow, else by the ring (:mod:`._ring`), which keeps the sum modulo 255.
Where few states read the inputs one at a time, one loop walks them
(:mod:`._walk`).

Size:
    O(T): seven characters a slot, two slots in three past eight inputs.
    n=8 zero: 119 chars, n=8 parity: 634 chars, n=8 and: 634 chars, n=10 random
    1847: 20,229 chars, n=12 random 1847: 60,888 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    symmetric_lookup,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.slow_acv_mammalian._ring import ringed
from esolangs.languages.slow_acv_mammalian._sums import DOUBLE, Sum, answers, meet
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


def slow_acv_mammalian(
    truth_table: str,
    *,
    cell_modulus: int = DEFAULT_MODULI.cell_modulus,
    io_modulus: int = DEFAULT_MODULI.io_modulus,
    leapfrog_resume: str = DEFAULT_MODULI.leapfrog_resume,
) -> str:
    """Return the shortest of the doubled sum, the ring and the walk."""
    moduli = MammalianModuli(cell_modulus, io_modulus, leapfrog_resume)
    n = _validate_truth_table(truth_table)
    if (constant := constant_output(truth_table)) is not None:
        return _constant_read(constant, n)
    projected = input_weights(truth_table, n)
    programs = [ringed(lookup, moduli) for lookup in signed_lookups(projected)]
    programs.append(_walked(truth_table, n, moduli))
    if (counted := symmetric_lookup(projected)) is not None:
        programs.append(_doubled(counted, moduli))
    best = _doubled(projected, moduli)
    return min((best, *(code for code in programs if code is not None)), key=len)


def _doubled(lookup: WeightedLookup, moduli: MammalianModuli) -> str:
    """Return the program that doubles its sum between reads.

    Each weight is a power of two, and none is over the one before it.
    """
    weights, table = lookup
    reads = [i for i, weight in enumerate(weights) if weight]
    gaps = [i - before - 1 for before, i in pairwise([-1, *reads])]
    count = sum(weights[i] >> _LOW > 0 for i in reads)
    if count:
        # The first high input read adds the least but for the last, which adds
        # under a stride.  An input doubles the zeros the next one pops, a pop a
        # cell it adds.
        order = [*reversed(range(count - 1)), *range(count - 1, len(reads))]
        table = read_at(table, order, len(reads))
    low = [weights[i].bit_length() for i in reads[count:]]
    turns = [one - other for one, other in pairwise(low)]
    late = len(weights) - 1 - reads[-1]
    lead = raised = first = 0
    st = Sum(moduli)
    # The table has to start past the code: the sum doubles up to seven times
    # in all, then takes whole moduli.
    while not first or max(len(st.out), st.size) > first:
        if first and lead < _LOW - low[0]:
            lead += 1
        elif first:
            raised += -((first - len(st.out)) // st.io)
        st = Sum(moduli)
        if count:
            _open_high(st)
        amounts = _amounts(count, st.io)
        for at, amount in enumerate(amounts):
            if at == count - 1:
                # Past it the sum's rest may differ from row to row.
                _raise(st, raised * st.io)
            st.discard(gaps[at])
            _add_high(st, amount)
        if not count:
            _raise(st, raised * st.io)
        st.seed((1 - st.seeds) % st.cell)
        st.double(lead)
        _add_low(st, turns, gaps[count:])
        # With array 0's head at 23 SPRINT stays there, so it fills the table.
        st.out.append("ACCEPT")
        st.seed(ARRAYS - 1)
        st.out += ["DIGEST", "LEAPFROG"]
        first = st.rest + ord("0") - (moduli.leapfrog_resume == "at")
    st.out += ["SEED"] * (first - len(st.out))
    return " ".join([*st.out, *answers(_slots(table, amounts, st.io), late, st)])


def _add_low(st: Sum, turns: Sequence[int], gaps: Sequence[int]) -> None:
    """Append every bit but the last, doubling the sum so often after each."""
    masked = False
    st.discard(gaps[0])
    for at, (turn, gap) in enumerate(zip(turns, gaps[1:], strict=True)):
        if not masked:
            # Ten hops on, array 11's sum, 12 doubled twice, is 48.
            st.out += ["SPRINT"] * 10 + [*DOUBLE] * 2 * (not at) + ["DIGEST"]
        st.out.append("ACCEPT")
        st.size += 1
        masked = not turn and not gap and at < len(turns) - 1
        if not masked:
            st.out += ["DIGEST", "SPRINT"]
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


def _open_high(st: Sum) -> None:
    """Give array 0 a 1 at cell 48 and a 0 at cell 49, and array 1 spare zeros.

    Array 0 then sums to a whole modulus with its head at 1.  At a sum of 1 the
    seventh doubling would append 255 where the last nine inputs are ones.
    """
    st.out += ["SPRINT", "EXCRETE", "EXCRETE", *["SPRINT"] * 10]
    st.out += ["EXCRETE"] * 47
    st.size += 47
    st.double()
    st.out.append("EXCRETE")
    st.size += 1
    _raise(st, st.io - 2)


def _add_high(st: Sum, amount: int) -> None:
    """Read a bit and add ``amount``, a multiple of the I/O modulus, on a 1.

    Zeros make the character the middle cell.  Popped, 48 or 49, it is the
    cell SPRINT hops by: a 0 raises array 1 in array 0's stead.  As many zeros
    are popped as cells were added, so array 0's length is the same either way.
    """
    st.out += ["ACCEPT", *["EXCRETE"] * (st.size + 1), "CONSUME", "SPRINT"]
    st.out += ["CONSUME", "EXCRETE"]
    st.size = 2 * st.size + 1
    rest, size = st.rest, st.size
    _raise(st, amount)
    st.out += [*["CONSUME"] * (st.size - size + 1), "EXCRETE"]
    st.rest, st.size = rest, size
    meet(st, 0, 1)


def _amounts(count: int, io: int) -> list[int]:
    """Return what each of the ``count`` inputs before the last eight adds.

    Blocks of 256 rows abut at an I/O modulus of 256.  At 255 two take three
    moduli: the last input adds one and 1, which seven doublings make half a block.
    """
    if not count:
        return []
    if io == 1 << _LOW:
        return [*(io << at for at in range(1, count)), io]
    return [*(3 * io << at for at in range(count - 1)), io + 1]


def _slots(table: str, amounts: Sequence[int], io: int) -> list[str]:
    """Return the answers by sum, and any answer in an idle slot."""
    # The last input's bit is the lowest in a block's number.
    adds = [
        amount // io * io + amount % io * (1 << _LOW - 1)
        for amount in (*amounts[-1:], *amounts[:-1])
    ]
    slots: list[str] = []
    for start in range(0, len(table), 1 << _LOW):
        begin = sum(add for at, add in enumerate(adds) if start >> _LOW + at & 1)
        slots += table[start] * (begin - len(slots))
        slots += table[start : start + (1 << _LOW)]
    return slots


def _walked(truth_table: str, n: int, moduli: MammalianModuli) -> str | None:
    """Return the walk over the inputs from the first essential one to the last."""
    if (moduli.cell_modulus, moduli.io_modulus) != (256, 255):
        return None
    used = essential_inputs(truth_table, n)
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
