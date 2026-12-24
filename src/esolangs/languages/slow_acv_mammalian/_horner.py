"""The Horner arm: array 0's sum doubles per input, so it names the row's slot.

``DIGEST EXCRETE`` on array 0 appends its sum, doubling it; ``ACCEPT`` at
accumulator 48 appends the bit itself.  Read most significant first, every
row's sum is ``base + row`` while no appended sum reaches the I/O modulus,
so the dispatch lands on the row's slot with no read levels or pools: 16
tokens an input.  Through eight essential inputs, or more where neighbouring
ones interchange: a run of them adds its bits undoubled, one token an input.
An ignored input is popped again (:meth:`._sums._Sums.discard`), or, past the
last essential one, read in the tail.

The ring (:func:`_ring`) keeps only the sum modulo the I/O modulus.  At 255
eight doublings are the identity, so an input weighs any power of two of either
sign, in any order, by the doublings after it.  An odd factor adds the input's
cell that many times (:func:`_times`), 39 chars each.
"""

from collections import Counter
from collections.abc import Sequence

from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    interchangeable_runs,
)
from esolangs.languages.slow_acv_mammalian._banking import _PRINT
from esolangs.languages.slow_acv_mammalian._sums import _IO_MODULUS, _replay, _Sums
from esolangs.languages.slow_acv_mammalian._tail import (
    _TOGGLE_ROOM,
    _gaps,
    _toggled,
    _ToggleTail,
)

#: After one SEED array k's head is k + 1, so SPRINT from k reaches 2k + 1.
_CYCLE = (0, 1, 3, 7, 15, 8, 17, 12, 2, 5, 11)
#: Head 3; four doublings make its sum 48, ACCEPT's XOR mask.
_Z = 2
#: An array on the cycle whose head, 13, is odd.
_ODD = 12
#: Arrays the opening jump may double: before Z on the cycle, not a print array.
_LAUNCH = tuple(a for a in _CYCLE[1 : _CYCLE.index(_Z)] if a not in _PRINT)


def _loop(st: _Sums, runs: tuple[int, ...], gaps: Sequence[int], bit: int) -> list[str]:
    """Read every input into array 0's sum, most significant first, onto ``st``.

    ``st`` stands on a launch array.  ``runs`` groups the essential inputs in
    read order and ``gaps`` counts the ignored ones before each.  A run's bits
    are appended with no doubling between them, so they add, and the sum
    doubles before a run until that run's count fits below it.
    """
    out: list[str] = []

    def emit(*tokens: str) -> None:
        _replay(st, tokens, bit)
        out.extend(tokens)

    def move(array: int) -> None:
        # Three SPRINTs walk Z -> 5 -> 11 -> 0 and eight walk 0 back to Z.
        if st.ptr != array:
            emit(*["DIGEST"] * bool(st.acc), *["SPRINT"] * (8 if array else 3))

    walk = _CYCLE.index(_Z) - _CYCLE.index(st.ptr)
    emit("EXCRETE", *["SPRINT"] * walk, *["DIGEST", "EXCRETE"] * 4)
    before = iter(gaps)
    for at, length in enumerate(runs):
        if at:
            move(0)
            emit(*["DIGEST", "EXCRETE"] * length.bit_length())
        for left in range(length - 1, -1, -1):
            if ignored := next(before):
                move(0)
                out.extend(st.discard(ignored))
            if left or at < len(runs) - 1:
                # On Z, DIGEST takes the accumulator to 48 and back to 0.
                move(_Z)
                emit(*["DIGEST"] * (not st.acc), "ACCEPT")
    # The last ACCEPT runs at acc 0 on array 0: it appends '0' or '1', so
    # array 0's last cell is nonzero for the closing LEAPFROG.
    move(0)
    emit("ACCEPT")
    return out


#: With array 0 ``[h, 0, S, B]``: the same cells with ``S + 2 (B + h)`` for S.
_TWICE = ["DIGEST", "EXCRETE", "CONSUME", "CONSUME", "EXCRETE"] * 2
#: The same to ``[h, 0, S + B + h]``.
_ONCE = ["EXCRETE", "DIGEST", "EXCRETE", *["CONSUME"] * 3]


def _times(st: _Sums, cell: int, odd: int) -> list[str]:
    """Add array 0's last cell, ``cell``, ``odd`` times over to the cell before it.

    Each DIGEST appends the whole sum, and popping the older sums leaves the
    newest.  ``st`` stands on array 0 as :meth:`._sums._Sums.reduce` leaves it
    and one cell more; the sum modulo the I/O modulus is all it keeps of them.
    """
    st.n0 = (st.n0 + (odd - 1) * cell + odd * st.h0) % st.io_modulus
    st.size0 = 3
    return _TWICE * (odd // 2) + _ONCE


def _ring(st: _Sums, weights: Sequence[int]) -> list[str] | None:
    """Read the inputs into array 0's sum by weight, onto ``st``.

    ``st`` stands on a launch array and ends on array 0 with the least row's
    sum: a positive weight counts on a 1, a negative one on a 0.  Trailing ignored
    inputs stay unread.  None where I/O 256, whose doublings only shift, would
    have to halve.
    """
    out: list[str] = []

    def emit(*tokens: str, bit: int = 0) -> None:
        _replay(st, tokens, bit)
        out.extend(tokens)

    emit("EXCRETE", *["SPRINT"] * (len(_CYCLE) - _CYCLE.index(st.ptr)))
    reads = [(i, weight) for i, weight in enumerate(weights) if weight]
    last = -1
    # Whether array 0 is ``[h, 0, S]``.
    flat = False
    for (i, weight), (_, after) in zip(reads, [*reads[1:], (0, 1)], strict=True):
        if ignored := i - last - 1:
            out.extend(st.discard(ignored))
        last = i
        odd, turn = _odd(weight)
        if odd > 1 and (ignored or not flat):
            out.extend(st.reduce())
        before = st.n0
        if weight > 0:
            emit("ACCEPT")
        else:
            # Array 12's sum is 13, and 48 + b XOR 13 is 61 - b.
            walk = _CYCLE.index(_ODD)
            emit(*["SPRINT"] * walk, "DIGEST", "ACCEPT", "DIGEST", bit=1)
            emit(*["SPRINT"] * (len(_CYCLE) - walk))
        if odd > 1:
            out.extend(_times(st, st.n0 - before, odd))
        turn -= _odd(after)[1]
        if turn < 0:
            if st.io_modulus != 255:
                return None
            turn += 8
        emit(*["DIGEST", "EXCRETE"] * turn)
        flat = odd > 1 and not turn
    return out


def _odd(weight: int) -> tuple[int, int]:
    """Return a weight's odd part, unsigned, and how often that is doubled."""
    weight = abs(weight)
    turn = (weight & -weight).bit_length() - 1
    return weight >> turn, turn


def _launch(array: int, doublings: int, io_modulus: int) -> int:
    """Return where the opening jump lands after doubling ``array``, or -1.

    -1 when a doubling appends 0: LEAPFROG needs a nonzero last cell
    (array 15 reaches 256 under I/O 256).
    """
    head = total = array + 1
    for _ in range(doublings):
        if not total % io_modulus:
            return -1
        total += total % io_modulus
    return total - head


def _horner(truth_table: str, n: int, io_modulus: int, resume: str) -> str | None:
    """Return the table, its tail, then the Horner loop behind an opening jump.

    ``None`` when the all-ones row's doublings wrap the I/O modulus: from
    nine inputs none of which interchange (:mod:`._horner`), or with one,
    whose only read is at acc 48.
    """
    if n < 2:
        return None
    lookup = input_weights(truth_table, n)
    gaps, late = _gaps(lookup.weights)
    # Neighbouring inputs the table cannot tell apart add their bits undoubled,
    # so a slot is a count per run: n + 1 slots when symmetric, at any n.
    runs = interchangeable_runs(lookup.table)[::-1]
    rows = 0
    for length in runs:
        rows = (rows << length.bit_length()) + length
    rows += 1
    # The dispatch sum starts above 48: more slots than this wrap it.
    if rows > _IO_MODULUS:
        return None
    entries = ["0"] * rows
    for row, answer in enumerate(lookup.table):
        at, slot = len(gaps), 0
        for length in runs:
            at -= length
            count = (row >> at & ((1 << length) - 1)).bit_count()
            slot = (slot << length.bit_length()) + count
        entries[slot] = answer
    model = []
    for bit in (0, 1):
        st = _Sums(io_modulus=io_modulus)
        _replay(st, ["SEED"])
        # The launch array's cells never reach array 0, so no sum depends on it.
        st.ptr = _LAUNCH[0]
        _loop(st, runs, gaps, bit)
        model.append(st.n0)
    base = model[0]
    if model[1] != base + rows - 1:
        return None
    # The dispatch sum ``A >= base`` must index past array 0 so SPRINT ignores it.
    if base < st.size0:
        return None
    end = base + rows
    # The first doubling past the table and a full tail.
    target, array, doublings = min(
        (target, array, doublings)
        for array in _LAUNCH
        for doublings in range(1, 16)
        if (target := _launch(array, doublings, io_modulus)) >= end + 48 + late
    )
    jump = _opening(array, doublings)
    if len(jump) >= base:  # pragma: no cover - at most 41 tokens
        raise AssertionError("the opening jump reaches the table")
    st = _Sums(io_modulus=io_modulus)
    early: list[str] = []
    if gaps[0] and 2 * gaps[0] + 3 + len(jump) < base:
        # The machine starts on array 0, so popping here saves the loop's walk
        # there and back; it has to fit ahead of the table.
        early = st.discard(gaps[0])
        gaps[0] = 0
    _replay(st, jump[:-1])
    st.ptr = array
    code = _loop(st, runs, gaps, 0)
    if st.n0 != base:  # pragma: no cover - the model above is the same loop
        raise AssertionError(f"the dispatch sum is {st.n0}, not {base}")
    return _landed(st, [*early, *jump], code, base, entries, target, late, resume)


def _opening(array: int, doublings: int) -> list[str]:
    """Return the jump over the table: ``array``'s head, doubled."""
    return [
        "SEED",
        *["SPRINT"] * _CYCLE.index(array),
        *["DIGEST", "EXCRETE"] * doublings,
        "DIGEST",
        "LEAPFROG",
    ]


def _landed(
    st: _Sums,
    opening: list[str],
    code: list[str],
    base: int,
    entries: Sequence[str],
    target: int,
    late: int,
    resume: str,
) -> str:
    """Put the table behind ``opening`` and its dispatch, on array 0, after ``code``."""
    end = base + len(entries)
    tail = _ToggleTail(0, late=late)
    tail.room = target - end
    tokens = [*opening, *["SEED"] * (target - len(opening)), *code, *tail.close(st)]
    slots = {base + at: entry for at, entry in enumerate(entries)}
    return _toggled(tokens, slots, base, end, tail, resume)


def _binary_classes(lookup: WeightedLookup) -> WeightedLookup:
    """Respell a count a class so that each class weighs a power of two.

    An index of other weights is a signed sum, returned as it is: no class
    there weighs one more than all the lighter inputs together.
    """
    sizes = Counter(weight for weight in lookup.weights if weight)
    spelled, reach, at = {}, 1, 1
    for weight in sorted(sizes):
        if weight != reach:
            return lookup
        spelled[weight] = at
        reach += weight * sizes[weight]
        at <<= sizes[weight].bit_length()
    if spelled.keys() == set(spelled.values()):
        return lookup
    table = ["0"] * (sum(spelled[w] * size for w, size in sizes.items()) + 1)
    for index, entry in enumerate(lookup.table):
        slot, rest = 0, index
        for weight in sorted(sizes, reverse=True):
            count, rest = divmod(rest, weight)
            slot += count * spelled[weight]
        table[slot] = entry
    return WeightedLookup(
        tuple(spelled.get(weight, 0) for weight in lookup.weights), "".join(table)
    )


def _ringed(lookup: WeightedLookup, io_modulus: int, resume: str) -> str | None:
    """Return the shortest program that indexes by the ring's sum, or None.

    The table's addresses are residues of the I/O modulus, past the opening
    jump: about 215 sums at most.
    """
    rows = len(lookup.table)
    if rows >= io_modulus:
        return None
    late = _gaps(lookup.weights)[1]
    programs = []
    for array in _LAUNCH:
        for doublings in range(1, 16):
            opening = _opening(array, doublings)
            target = _launch(array, doublings, io_modulus)
            bases = range(
                len(opening) + 1,
                min(io_modulus, target - _TOGGLE_ROOM - late + 1) - rows + 1,
            )
            if not bases:
                continue
            st = _Sums(io_modulus=io_modulus)
            _replay(st, opening[:-1])
            st.ptr = array
            if (code := _ring(st, lookup.weights)) is None:
                return None
            # A SEED adds one to the sum: step the least row onto a base.
            seeds = min((base - st.h0 - st.n0) % io_modulus for base in bases)
            _replay(st, ["SEED"] * seeds)
            code += [*["SEED"] * seeds, *st.reduce()]
            programs.append(
                _landed(st, opening, code, st.n0, lookup.table, target, late, resume)
            )
            break
    return min(programs, key=len, default=None)
