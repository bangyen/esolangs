"""Build-time machine-state model for the SLOW ACV MAMMALIAN generator.

:class:`_Sums` tracks the heads of all 23 arrays, the two big non-head sums
(arrays 0 and 16), the accumulator, the pointer, and the cells of the small
arrays the machine indexes into.  :func:`_replay` and :func:`_apply` evolve
it token by token as the interpreter would.  Every build step emits its
tokens against this model and asserts it agrees with the token-level
arithmetic, so a finished build is correct by construction.
"""

from collections.abc import Iterable, Sequence
from math import gcd

from esolangs.languages.slow_acv_mammalian.dialect import ARRAYS as _ARRAYS
from esolangs.languages.slow_acv_mammalian.dialect import MammalianModuli

#: The weight array, tracked as head plus non-head sum (like array 0)
#: because the construction only ever reads it through ``DIGEST``.
_W = 16

#: Cell arithmetic modulus: ``SEED`` steps array ``k``'s head by ``k + 1``.
_MODULUS = 256

#: Default I/O modulus: ``EXCRETE`` appends ``acc`` mod this.
_IO_MODULUS = 256


# The read node's second seed run.  The aim class fixes ``first & 48 == 16``,
# and XORing bits 4-5 from ``01`` to ``10`` is ``+16``, so this run is what
# lands the accumulator on the clean digit 48 -- it is not a free knob.
_J2 = 16


def _aim(start: int) -> int:
    """Return the seed count putting ``start + j1`` on the aim class.

    Even values whose bits 4-5 are ``01``: 16 residues per 256, at most 49
    apart, so the head stays far under the 255 a mid-run wrap needs.
    """
    offset = (start - _J2) % 64
    if offset <= 14:
        # Inside a class block; an odd ``start`` steps to the next even.
        return start % 2
    return 64 - offset


def _seeds_onto(
    head: int, step: int, targets: Iterable[int], modulus: int = _MODULUS
) -> int:
    """Fewest ``SEED``s stepping ``head`` by ``step`` onto one of ``targets``.

    An even ``step`` (an odd array) reaches only the targets ``head``'s
    multiple of ``gcd(step, modulus)`` away.
    """
    common = gcd(step, modulus)
    modulus //= common
    inverse = pow(step // common, -1, modulus)
    return min(
        (target - head) // common * inverse % modulus
        for target in targets
        if (target - head) % common == 0
    )


def _read_seeds(head: int, total: int, modulus: int, *, headroom: int = _J2 + 1) -> int:
    """Reach the earliest head whose two DIGEST sums XOR to 48, leaving ``headroom``.

    The head must take ``headroom - 1`` more SEEDs without wrapping.  At
    most 115: a head past 190 first steps through zero, under 66 SEEDs.
    """
    count = _aim(total + head)
    if head + count > modulus - headroom:
        count = modulus - head + _aim(total)
    return count


def _discard(size: int, reads: int) -> list[str]:
    """Read ``reads`` inputs onto array 0, ``size`` cells long, and pop them.

    Runs on array 0 with a clear accumulator.  Zeros pad the array until the
    bits are its middle cells.  CONSUME sets the accumulator, so one more pop,
    a zero, clears it: only the length changes, to ``2 * size``.
    """
    return [
        *["ACCEPT"] * reads,
        *["EXCRETE"] * (size + 1),
        *["CONSUME"] * (reads + 1),
    ]


class _Sums:
    """Build-time machine state: heads, the two big sums, the small cells.

    Arrays 0 and 16 are only ever read through ``DIGEST`` and through
    ``SPRINT``'s ``curr[0]``, so a head and a non-head sum say everything
    about them.  The pool and print arrays *are* indexed, by ``CONSUME``
    and by ``SPRINT``'s ``curr[acc]``, so those carry their cells.  Array 0's
    length ``size0`` is how far :meth:`discard` pads.
    """

    __slots__ = (
        "acc",
        "cells",
        "heads",
        "io_modulus",
        "n0",
        "nw",
        "ptr",
        "size0",
        "thrifty",
    )

    def __init__(self, *, io_modulus: int = _IO_MODULUS, thrifty: bool = True) -> None:
        self.io_modulus = MammalianModuli(io_modulus=io_modulus).io_modulus
        # Thrifty solves pick the cheapest byte a cell allows; the forced
        # ones can merge better downstream, so the two builds race.
        self.thrifty = thrifty
        self.heads = [0] * _ARRAYS
        self.cells: dict[int, list[int]] = {}
        self.n0 = self.nw = self.acc = self.ptr = 0
        self.size0 = 1

    def clone(self) -> "_Sums":
        out = _Sums.__new__(_Sums)
        out.io_modulus, out.thrifty = self.io_modulus, self.thrifty
        out.heads = list(self.heads)
        out.cells = {key: list(val) for key, val in self.cells.items()}
        out.n0, out.nw, out.acc, out.ptr = self.n0, self.nw, self.acc, self.ptr
        out.size0 = self.size0
        return out

    @property
    def h0(self) -> int:
        """Return array 0's head."""
        return self.heads[0]

    @property
    def hw(self) -> int:
        """Return array 16's head."""
        return self.heads[_W]

    @hw.setter
    def hw(self, value: int) -> None:
        self.heads[_W] = value

    def arr0(self) -> list[int]:
        """Array 0 as the two-cell stand-in the sum arithmetic works on."""
        return [self.heads[0], self.n0]

    def rest(self, arr: int) -> int:
        """Return the non-head sum of array ``arr``."""
        if arr == 0:
            return self.n0
        if arr == _W:
            return self.nw
        return sum(self.cells.get(arr, ()))

    def append(self, arr: int, byte: int) -> None:
        """Append ``byte`` to array ``arr``, as ``EXCRETE`` does."""
        if arr == 0:
            self.n0 += byte
            self.size0 += 1
        elif arr == _W:
            self.nw += byte
        else:
            self.cells.setdefault(arr, []).append(byte)

    def discard(self, reads: int) -> list[str]:
        """Read ``reads`` inputs and drop them (:func:`_discard`)."""
        if self.ptr or self.acc:  # pragma: no cover - callers plant first
            raise AssertionError("a discard starts on array 0 with a clear accumulator")
        tokens = _discard(self.size0, reads)
        self.size0 *= 2
        return tokens

    def reduce(self) -> list[str]:
        """Leave array 0 its head, a zero and its sum modulo the I/O modulus.

        The sum is appended, then a zero, so CONSUMEs take every cell from the
        first to the sum, the sum last, and it is appended again.
        """
        if self.ptr or self.acc:  # pragma: no cover - the ring ends there
            raise AssertionError("a reduction starts on array 0, accumulator clear")
        self.n0 = (self.h0 + self.n0) % self.io_modulus
        tokens = ["DIGEST", *["EXCRETE"] * 2, *["CONSUME"] * self.size0, "EXCRETE"]
        self.size0 = 3
        return tokens

    def full(self, arr: int) -> list[int]:
        """Return array ``arr`` cell by cell; only small arrays have cells."""
        return [self.heads[arr], *self.cells.get(arr, ())]


def _advance_heads(st: _Sums, seeds: int) -> None:
    """Step every head by ``seeds`` ``SEED`` runs: array ``k`` gains ``k + 1`` each."""
    for arr in range(_ARRAYS):
        st.heads[arr] = (st.heads[arr] + (arr + 1) * seeds) % _MODULUS


def _replay(st: _Sums, tokens: Sequence[str], bit: int = 0) -> None:
    """Apply a token run to ``st``.  ``LEAPFROG`` moves only the cursor."""
    seeds = 0
    for tok in tokens:
        if tok == "SEED":
            seeds += 1
            continue
        if seeds:
            _advance_heads(st, seeds)
            seeds = 0
        _apply(st, tok, bit)
    _advance_heads(st, seeds)


def _apply(st: _Sums, tok: str, bit: int) -> None:
    """Apply one non-``SEED`` token to ``st``."""
    if tok == "DIGEST":
        st.acc ^= st.heads[st.ptr] + st.rest(st.ptr)
    elif tok == "EXCRETE":
        st.append(st.ptr, st.acc % st.io_modulus)
        st.acc = 0
    elif tok == "ACCEPT":
        # At 48 it appends the bit; at 0, the digit (the Horner arm's last
        # read, and the ring's); at 13, 61 less the bit (the ring's).
        if st.acc % _MODULUS not in (0, 13, 48):
            raise AssertionError(
                f"ACCEPT entered with acc % {_MODULUS} == {st.acc % _MODULUS}"
            )
        st.append(0, (48 + bit) ^ st.acc % _MODULUS)
    elif tok == "CONSUME":
        cells = st.cells[st.ptr]
        mid = len(cells) // 2
        if mid < 1:  # pragma: no cover - the pools are built long enough
            raise AssertionError("CONSUME would take the head")
        st.acc = cells.pop(mid - 1)
    elif tok == "SPRINT":
        cells = st.full(st.ptr)
        if not 0 <= st.acc < len(cells):
            raise AssertionError(f"SPRINT index {st.acc} outside array {st.ptr}")
        st.ptr = (st.ptr + cells[st.acc]) % _ARRAYS


def _print_chunk_seeds(
    head: int, step: int, rest: int, cell_modulus: int, io_modulus: int
) -> int:
    """Reach one of the 31 highest output residues with the shortest seed run."""
    heads = (
        target
        for byte in range(io_modulus - 31, io_modulus)
        for target in range((byte - rest) % io_modulus, cell_modulus, io_modulus)
    )
    return _seeds_onto(head, step, heads, cell_modulus)


def _leaf(digit: int, *, unit: int) -> list[str]:
    """Select a print bank and jump to its shared tail from one leaf slot."""
    body = ["EXCRETE", *["SEED"] * digit, "SPRINT", "DIGEST", "LEAPFROG"]
    assert len(body) < unit
    return [*body, *["SEED"] * (unit - len(body) - 1), "SPRINT"]


def _crossing_head(rest: int) -> int:
    """Return a head whose sum and successor's sum XOR to 255 in the low byte.

    No SEED makes head 255 in 255-cell arithmetic, so the I/O byte 255 is
    synthesized from adjacent sums crossing 127/128 (or 255/256).
    """
    first = (127 - rest) % 256
    return (255 - rest) % 256 if first >= 254 else first


def _crossing_pair(rest: int, value: int) -> tuple[int, int]:
    """Return the crossing head for ``rest`` and the head it unlocks for ``value``."""
    return _crossing_head(rest), ((value ^ 255) - rest) % 256
