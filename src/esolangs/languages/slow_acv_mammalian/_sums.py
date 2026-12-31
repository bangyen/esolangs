"""Array 0's sum while a program is built, and the tail its slots run into."""

from collections.abc import Sequence
from functools import cache
from itertools import pairwise

from esolangs.languages.slow_acv_mammalian.constants import (
    ARRAYS,
    CELL_MODULUS,
    IO_MODULUS,
)

DOUBLE = ("DIGEST", "EXCRETE")
#: The arrays whose heads can print at once, 0 and 1.
PRINTS = (15, 10, 2, 18)


class Sum:
    """The tokens so far, and array 0's sum in the least row.

    A SEED moves every head alike, so ``seeds`` gives them all.  ``counts`` says the
    slots are :func:`counted`, so array 2 stays the head, its doublings and 48.
    """

    def __init__(self, *, counts: bool = False) -> None:
        self.cell, self.io = CELL_MODULUS, IO_MODULUS
        self.counts = counts
        self.out = ["SEED"]
        self.seeds = 1
        #: Array 0's sum without its head, and its length.
        self.rest, self.size = 0, 1
        #: How far the most row's sum is past the least row's.
        self.spread = 0
        #: Array 0's cells that hold 0 or 1 on every row, past the head.
        self.bits: set[int] = set()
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
        """Append the sum modulo the I/O modulus, ``times`` over.

        Every row's sum must double alike, so none may pass the modulus.
        """
        for _ in range(times):
            self.out += DOUBLE
            cell = (self.head(0) + self.rest) % self.io
            if cell + self.spread >= self.io:
                raise WrappedError
            self.rest += cell
            self.spread *= 2
            self.size += 1

    def discard(self, reads: int) -> None:
        """Read ``reads`` ignored inputs and pop them again.

        Zeros pad the array until its bits are the middle cells.  One more
        CONSUME, of a zero, clears the accumulator.
        """
        if reads:
            self.out += ["ACCEPT"] * reads + ["EXCRETE"] * (self.size + 1)
            self.out += ["CONSUME"] * (reads + 1)
            self.bits |= {*range(self.size, 2 * self.size)}
            self.size *= 2


class WrappedError(ValueError):
    """A doubling that some row's sum would take past the I/O modulus."""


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


def counted(slots: Sequence[str], late: int, st: Sum) -> list[str]:
    """Return the slots and the tail, where a SEED turns the answer.

    Array 2 holds its head, ``3, 6, 12, 24`` and 48; the head is odd as the SEEDs
    are.  FISSION on a 0 or 1 puts a 0 before array 0's
    head, so two SEEDs send the pointer to array 2.  An EXCRETE or more first moves
    array 0's middle on to such a cell, if it is on none.  CONSUMEs leave array
    2 its head and a 0, and 48 accumulated.  Halving the head onto both ends
    takes its low bit off the sum, so the two DIGESTs add that bit to the 48.
    """
    # Array 0 holds st.size cells; the EXCRETEs append the sum after them.
    pads = 0
    while (at := (st.size + pads - 1) // 2) not in st.bits and at < st.size + 1:
        pads += 1
    end = str(st.seeds % 2)
    out = [
        "SPRINT" if answer == following else "SEED"
        for answer, following in pairwise([*slots, end])
    ]
    out += [*["EXCRETE"] * pads, "FISSION", *["EXCRETE"] * (not pads)]
    out += ["SEED", "SEED", "SPRINT", *["ACCEPT"] * late, "EXCRETE"]
    return [*out, *["CONSUME"] * 5, "DIGEST", "FISSION", "DIGEST", "PRONOUNCE"]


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
