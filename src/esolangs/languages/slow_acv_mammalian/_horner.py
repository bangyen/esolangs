"""The Horner arm: array 0's sum doubles per input, so it names the row's slot.

``DIGEST EXCRETE`` on array 0 appends its sum, doubling it; ``ACCEPT`` at
accumulator 48 appends the bit itself.  Read most significant first, every
row's sum is ``base + row`` while no appended sum reaches the I/O modulus,
so the dispatch lands on the row's slot with no read levels or pools: 16
tokens an input.  Through eight inputs.
"""

from esolangs.languages.slow_acv_mammalian._banking import _PRINT

#: After one SEED array k's head is k + 1, so SPRINT from k reaches 2k + 1.
_CYCLE = (0, 1, 3, 7, 15, 8, 17, 12, 2, 5, 11)
#: Head 3; four doublings make its sum 48, ACCEPT's XOR mask.
_Z = 2
#: Arrays the opening jump may double: before Z on the cycle, not a print array.
_LAUNCH = tuple(a for a in _CYCLE[1 : _CYCLE.index(_Z)] if a not in _PRINT)


def _loop(n: int, launch: int) -> list[str]:
    """Read every input into array 0's sum, most significant first."""
    walk = _CYCLE.index(_Z) - _CYCLE.index(launch)
    tokens = ["EXCRETE", *["SPRINT"] * walk, *["DIGEST", "EXCRETE"] * 4]
    # On Z: DIGEST takes acc to 48, ACCEPT appends the bit, DIGEST clears;
    # three SPRINTs walk Z -> 5 -> 11 -> 0 and eight walk 0 back to Z.
    read, back, out = ["DIGEST", "ACCEPT", "DIGEST"], ["SPRINT"] * 3, ["SPRINT"] * 8
    tokens += read + back
    for k in range(1, n):
        tokens += ["DIGEST", "EXCRETE"]
        # The last ACCEPT runs at acc 0: it appends '0' or '1', so array 0's
        # last cell is nonzero for the closing LEAPFROG.
        tokens += ["ACCEPT"] if k == n - 1 else out + read + back
    return tokens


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
