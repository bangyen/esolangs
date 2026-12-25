"""Array 0's sum while a program is built, and the tail its slots run into."""

from collections.abc import Sequence
from functools import cache
from itertools import pairwise

from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS, MammalianModuli

DOUBLE = ("DIGEST", "EXCRETE")
#: The arrays whose heads can print at once, 0 and 1, at either cell modulus.
PRINTS = (15, 10, 2, 18)


class Sum:
    """The tokens so far, and array 0's sum in the least row.

    A SEED moves every head alike, so ``seeds`` gives them all.
    """

    def __init__(self, moduli: MammalianModuli) -> None:
        self.cell, self.io = moduli.cell_modulus, moduli.io_modulus
        self.out = ["SEED"]
        self.seeds = 1
        #: Array 0's sum without its head, and its length.
        self.rest, self.size = 0, 1
        #: The pointer, and what other arrays hold after their heads.
        self.at = 0
        self.pools: dict[int, list[int]] = {}

    def head(self, array: int, seeds: int | None = None) -> int:
        """Return an array's head."""
        return head(array, self.seeds if seeds is None else seeds, self.cell)

    def onto(self, array: int, seeds: int | None = None) -> int:
        """Return where SPRINT moves the pointer from ``array``."""
        return (array + self.head(array, seeds)) % ARRAYS

    def go(self, array: int) -> None:
        """Move the pointer to ``array`` in one hop, or stay there."""
        if self.at != array:
            while self.onto(self.at) != array:
                self.seed()
            self.out.append("SPRINT")
            self.at = array

    def seed(self, times: int = 1) -> None:
        """Move the heads on."""
        self.out += ["SEED"] * times
        self.seeds += times

    def double(self, times: int = 1) -> None:
        """Append the sum modulo the I/O modulus, ``times`` over."""
        for _ in range(times):
            self.out += DOUBLE
            self.rest += (self.head(0) + self.rest) % self.io
            self.size += 1

    def discard(self, reads: int) -> None:
        """Read ``reads`` ignored inputs and pop them again.

        Zeros pad the array until its bits are the middle cells.  One more
        CONSUME, of a zero, clears the accumulator.
        """
        if reads:
            self.out += ["ACCEPT"] * reads + ["EXCRETE"] * (self.size + 1)
            self.out += ["CONSUME"] * (reads + 1)
            self.size *= 2


def head(array: int, seeds: int, cell: int) -> int:
    """Return the head of ``array`` after ``seeds`` SEEDs."""
    return (array + 1) * seeds % cell


@cache
def _printing(one: int, zero: int, cell: int) -> tuple[int, ...]:
    """Return the SEED counts at which two arrays' heads are ``1`` and ``0``."""
    return tuple(
        seeds
        for seeds in range(cell)
        if head(one, seeds, cell) == ord("1") and head(zero, seeds, cell) == ord("0")
    )


@cache
def _tail(seeds: int, cell: int) -> tuple[int, int, int]:
    """Return the SEEDs before each hop and the print, the fewest in all."""
    found = []
    for first in range(1, ARRAYS):
        one = head(0, seeds + first, cell) % ARRAYS
        for second in range(cell):
            at = seeds + first + second
            to_one = (one + head(one, at, cell)) % ARRAYS
            to_zero = head(0, at, cell) % ARRAYS
            if one and to_one != one:
                found += [
                    (first, second, (total - at) % cell)
                    for total in _printing(to_one, to_zero, cell)
                ]
    return min(found, key=sum)


def answers(slots: Sequence[str], late: int, st: Sum) -> list[str]:
    """Return the slots and the tail, entered on array 0 with the sum accumulated.

    Array 0's head is a multiple of 23, so SPRINT stays there.  A slot turns the
    accumulator between the sum, for a 0, and 0, for a 1.  ``late`` ignored
    inputs are read once that has chosen the array.
    """
    out = [
        "SPRINT" if answer == following else "DIGEST"
        for answer, following in pairwise([*slots, "0"])
    ]
    first, second, third = _tail(st.seeds, st.cell)
    out += [*["SEED"] * first, "SPRINT", "EXCRETE", *["ACCEPT"] * late]
    out += [*["SEED"] * second, "SPRINT", *["SEED"] * third]
    return [*out, "DIGEST", "PRONOUNCE"]
