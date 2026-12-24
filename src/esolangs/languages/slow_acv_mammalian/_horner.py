"""The Horner arm: array 0's sum doubles per input, so it names the row's slot.

``DIGEST EXCRETE`` on array 0 appends its sum, doubling it; ``ACCEPT`` at
accumulator 48 appends the bit itself.  Read most significant first, every
row's sum is ``base + row`` while no appended sum reaches 255, so the dispatch
lands on the row's slot with no read levels or pools: 16 tokens an input.  The
loop runs first and the table follows it.  Through eight essential inputs, or
more where neighbouring ones interchange: a run of them adds its bits
undoubled, one token an input.  An ignored input is popped again
(:meth:`._sums._Sums.discard`), or, past the last essential one, read in the tail.

The ring (:func:`_ring`) keeps only the sum modulo the I/O modulus.  At 255
eight doublings are the identity, so an input weighs any power of two of either
sign, in any order, by the doublings after it.  An odd factor adds the input's
cell that many times (:func:`_times`), 39 chars each.
"""

from collections import Counter
from collections.abc import Sequence
from itertools import pairwise, product

from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    interchangeable_runs,
)
from esolangs.languages.slow_acv_mammalian._sums import _replay, _Sums
from esolangs.languages.slow_acv_mammalian._tail import (
    _TOGGLE_ROOM,
    _gaps,
    _toggled,
    _ToggleTail,
)

#: After one SEED array k's head is k + 1, so SPRINT from k reaches 2k + 1.
_CYCLE = (0, 1, 3, 7, 15, 8, 17, 12, 2, 5, 11)
#: Its sum, 12, makes 48 in two doublings, ACCEPT's XOR mask.
_MASK = 11
#: An array on the cycle whose head, 13, is odd.
_ODD = 12
#: Arrays the opening jump may double: the ring reads past them.
_LAUNCH = (1, 3, 7, 15, 8, 17)


def _loop(
    st: _Sums, runs: tuple[int, ...], gaps: Sequence[int], spare: int, *, folded: bool
) -> list[str] | None:
    """Read every input into array 0's sum, most significant first, onto ``st``.

    ``runs`` groups the essential inputs in read order and ``gaps`` counts the
    ignored ones before each.  A run's bits are appended with no doubling
    between them, so they add, and the sum doubles before a run until that
    run's count fits below it; ``spare`` doublings lead.  A discard costs array
    0's length and doubles that, so ``folded`` reduces the array first, which
    adds its head, 1, to the sum.  None when a doubling would append 255 or
    more, where the two I/O moduli part.
    """
    out: list[str] = []
    before = iter(gaps)
    top = 1

    def emit(*tokens: str) -> None:
        _replay(st, tokens)
        out.extend(tokens)

    def move(array: int) -> None:
        if st.ptr != array:
            hops = (_CYCLE.index(array) - _CYCLE.index(st.ptr)) % len(_CYCLE)
            emit(*["DIGEST"] * bool(st.acc), *["SPRINT"] * hops)

    # Leading ones cost least before the sum grows.
    move(0)
    if ignored := next(before):
        out.extend(st.discard(ignored))
    for at, length in enumerate(runs):
        move(0)
        for _ in range(length.bit_length() if at else spare):
            if top >= 255:
                return None
            top *= 2
            emit("DIGEST", "EXCRETE")
        top += length
        for left in range(length - 1, -1, -1):
            if (at or left < length - 1) and (ignored := next(before)):
                move(0)
                if folded and top < 255:
                    out.extend(st.reduce())
                    top += 1
                out.extend(st.discard(ignored))
            if left or at < len(runs) - 1:
                move(_MASK)
                if not st.rest(_MASK):
                    emit(*["DIGEST", "EXCRETE"] * 2)
                # On the mask, DIGEST takes the accumulator to 48 and back to 0.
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
    """Return the Horner loop, then its table and tail, or None.

    Array 0's sum starts at 1 and doubles ``k`` times in all, so the least row's
    slot is token ``2^k + 47``.  Where scattered ignored inputs push the loop
    past that, the table goes first, behind an opening jump.  None from nine
    inputs none of which interchange.
    """
    lookup = input_weights(truth_table, n)
    gaps, late = _gaps(lookup.weights)
    # Neighbouring inputs the table cannot tell apart add their bits undoubled,
    # so a slot is a count per run: n + 1 slots when symmetric, at any n.
    runs = interchangeable_runs(lookup.table)[::-1]
    shifts = sum(length.bit_length() for length in runs[1:])
    # Each doubling at least doubles the 1 the sum starts at: nine append 256.
    if shifts > 8:
        return None
    entries = _run_slots(lookup.table, runs)
    programs = []
    for spare, folded in product(range(9 - shifts), (False, True)):
        st = _Sums(io_modulus=io_modulus)
        _replay(st, ["SEED"])
        if (code := _loop(st, runs, gaps, spare, folded=folded)) is None:
            continue
        # With array 0's head at 23, SPRINT stays there, so it fills the table.
        code = ["SEED", *code, *["SEED"] * 22, "DIGEST", "LEAPFROG"]
        base = st.n0 - (resume == "at")
        # The sum must index past array 0 so SPRINT ignores it.
        if max(len(code), st.size0) <= base:
            code += ["SEED"] * (base - len(code))
            programs.append(" ".join([*code, *_answers(entries, late)]))
    if programs:
        return min(programs, key=len)
    if shifts > 7:
        return None
    st = _Sums(io_modulus=io_modulus)
    _replay(st, ["SEED"])
    if _loop(st, runs, gaps, 7 - shifts, folded=True) is None:
        return None
    # The first doubling past the table and a full tail.
    end = st.n0 + len(entries) + _TOGGLE_ROOM + late
    fits = [
        (target, array, doublings)
        for array in _LAUNCH
        for doublings in range(1, 16)
        if (target := _launch(array, doublings, io_modulus)) >= end
    ]
    if not fits:
        return None
    target, array, doublings = min(fits)
    opening = _opening(array, doublings)
    st = _Sums(io_modulus=io_modulus)
    _replay(st, [*opening, "EXCRETE"])
    # The array the opening doubles never reaches array 0, so the sum is the same.
    code = ["EXCRETE", *(_loop(st, runs, gaps, 7 - shifts, folded=True) or [])]
    return _landed(st, opening, code, st.n0, entries, target, late, resume)


def _answers(entries: Sequence[str], late: int) -> list[str]:
    """Return the slots and the tail, entered on array 0 at its sum with head 23."""
    # A slot turns the accumulator between the sum, ``0``, and 0, ``1``.
    out = [
        "SPRINT" if answer == following else "DIGEST"
        for answer, following in pairwise([*entries, "0"])
    ]
    # Four SEEDs on, SPRINT sends 0 to array 4 and the sum nowhere; eleven more
    # send those to arrays 10 and 15, whose heads are the digits after 13.
    out += [*["SEED"] * 4, "SPRINT", "EXCRETE", *["ACCEPT"] * late]
    return [*out, *["SEED"] * 11, "SPRINT", *["SEED"] * 13, "DIGEST", "PRONOUNCE"]


def _run_slots(table: str, runs: tuple[int, ...]) -> list[str]:
    """Return the answers by a count a run, unreachable slots like the next one.

    ``runs`` groups the inputs, most significant first.
    """
    rows = 0
    for length in runs:
        rows = (rows << length.bit_length()) + length
    entries = [""] * (rows + 1)
    for row, answer in enumerate(table):
        at, slot = sum(runs), 0
        for length in runs:
            at -= length
            count = (row >> at & ((1 << length) - 1)).bit_count()
            slot = (slot << length.bit_length()) + count
        entries[slot] = answer
    for slot in range(rows - 1, -1, -1):
        entries[slot] = entries[slot] or entries[slot + 1]
    return entries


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
