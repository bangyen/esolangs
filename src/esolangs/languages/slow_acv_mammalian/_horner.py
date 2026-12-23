"""The Horner arm: array 0's sum doubles per input, so it names the row's slot.

``DIGEST EXCRETE`` on array 0 appends its sum, doubling it; ``ACCEPT`` at
accumulator 48 appends the bit itself.  Read most significant first, every
row's sum is ``base + row`` while no appended sum reaches the I/O modulus,
so the dispatch lands on the row's slot with no read levels or pools: 16
tokens an input.  Through eight essential inputs, or more where neighbouring
ones interchange: a run of them adds its bits undoubled, one token an input.
An ignored input is popped again (:meth:`._sums._Sums.discard`), or, past the
last essential one, read in the tail.
"""

from collections.abc import Sequence

from esolangs.languages.slow_acv_mammalian._banking import _PRINT
from esolangs.languages.slow_acv_mammalian._sums import _replay, _Sums

#: After one SEED array k's head is k + 1, so SPRINT from k reaches 2k + 1.
_CYCLE = (0, 1, 3, 7, 15, 8, 17, 12, 2, 5, 11)
#: Head 3; four doublings make its sum 48, ACCEPT's XOR mask.
_Z = 2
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
