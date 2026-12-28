"""Collatz Multiverse cells spelled by quotients and halved whatever their parity.

A cell is the number ``N`` whose bits are its rows.  ``t = a x + b`` run on an odd
``t`` spells ``a t + b``, so ``N`` is spelled backwards from any ``a`` and ``b`` that
leave an odd quotient.  Both names then carry bits.  A constant is the number of its
own line, or 2 over the last in a loop that runs twice, and a loop fills an array a
line (:func:`_fill`; n=12 random 1847: 11,266 -> 9,267 chars).

An assignment halves an even value and cannot clear it, so each step of the
reading loop takes fresh cells.  Of ``t`` and ``t - 1`` one is odd: assigning zero
clears that one and halves the other, and their sum is ``t // 2``.
"""

from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import batched, count, islice, pairwise
from math import gcd, prod

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.languages.collatz_multiverse._constants import _PAD, _cm_plan, named

#: Names the program spells itself.
_TAKEN = frozenset("ABDEPQUVegijprstxz")

#: Over a cell's rows: 6, so that no prefix is 3 or the loop's last index.
_TOP = "110"

#: Lines of a pass of the constants' loop, over its base: twice three.
_PASS = 6

#: Even constants the program needs, as lines run twice, for a base under them.
_EVEN = {4: "k4=k3 x+k1", _PASS: f"k{_PASS}=k1 x+k3"}

#: The base from 4,096 rows on.  More names spell shorter, but a digit tries them all,
#: which would not stay linear in the table.
_MOST = 9

#: Digits tried at a time among the arrays.  One is 2 to 3% longer at n=12 to 14.
_FITS = 4

#: Line numbers named after the setup when one cell holds the table: 38 to 50 at n=8.
_POOL = 13

#: What the loop reads.
_FIRST = ("E[k3]=z x+k1", "i=z x+k1", "j=z x+k3", "E=z x+k1")

#: The loop's lines.  Control falls through them once, with ``r`` still zero and
#: ``E[3]`` one, and leaves ``i`` at 3.  From then on they jump back until ``E[i]`` is
#: one, which adds its own number and lands on the last four lines.
_LOOP = (
    "P[j]=z x+k1",
    "P[j]=P[i] x+Q[i]",
    "Q[j]=z x+negativeOne",
    "Q[j]=k1 x+P[j]",
    "P[j]=z x+z",
    "Q[j]=z x+z",
    "i=k1 x+k2",
    "j=k1 x+k2",
    "lineNumber=E[i] x+r",
)

#: ``E[p]`` is one at 0 alone, an odd last ``t``.
_LAST = (
    "p=z x+P[i]",
    f"k1=E[p] x+k{_ASCII_ZERO},DO PRINT.",
    "z=z x+z",
    "lineNumber=z x+negativeOne",
)

#: ``i = 2 i + D[input]`` keeps ``i`` at 3 plus twice the row read so far.
_DIGITS = ("D[k1]=z x+negativeOne", "D=z x+negativeOne", "D=k3 x+z")


def cell_bits(n: int) -> int:
    """Inputs that pick a row within a cell; spelling stays linear in the table."""
    return min(n, max(9, (n + 8) // 2))


class _Lines:
    """The program's lines, some of them at numbers of their own."""

    def __init__(self, start: int, last: int, spare: list[str]) -> None:
        """Name the numbers to ``last``; the loop follows line ``start``, an even one.

        Its exit lands ``start`` lines past its jump, and the lines between end in a
        jump over the last four.
        """
        self.found: list[str] = []
        self.known: set[int] = set()
        self.own: dict[int, str] = {}
        #: Lines to come at any place, before pads.
        self.spare = spare
        leave = 2 * start + 9
        rest = ["lineNumber=k1 x+k4", *_LAST]
        for first, lines in (
            (start - len(_FIRST) + 1, (*_FIRST, *_LOOP)),
            (leave, rest),
        ):
            self.own |= dict(enumerate(lines, first))
        self.end = leave + len(_LAST)
        for value in range(1, last + 1):
            self.capture(value)

    def capture(self, value: int) -> None:
        """Name a number by the line of that number."""
        self.own[value] = f"k{value}=z x+lineNumber"
        self.known.add(value)

    def add(self, *lines: str) -> None:
        """Append lines, and those whose own numbers come up between them."""
        for line in lines:
            self._settle()
            self.found.append(line)
        self._settle()

    def _settle(self) -> None:
        while line := self.own.get(len(self.found) + 1):
            self.found.append(line)

    def jumping(self, lines: list[str]) -> None:
        """Append lines that stay together and end in a jump, on an odd line."""
        while (len(self.found) + len(lines)) % 2 == 0 or any(
            len(self.found) < at <= len(self.found) + len(lines) for at in self.own
        ):
            self.add(self.spare.pop() if self.spare else _PAD)
        self.found += lines
        self._settle()

    def constant(self, value: int) -> None:
        """Name ``value`` if nothing does yet."""
        if value in self.known or not value:
            return
        self.name(f"k{value}", value)
        self.known.add(value)

    def name(self, target: str, value: int) -> None:
        """Set a zero ``target`` to ``2 b + c``, with ``b`` odd and ``c`` under 4."""
        half, rest = _cm_plan(value)
        self.constant(half)
        self.constant(rest)
        addend = f"k{rest}" if rest else "z"
        self.add(f"{target}=z x+k{half}", f"{target}=k2 x+{addend}")


class _Speller:
    """Spell odd numbers from named values, by the largest factors that fit.

    Under the largest value only ``constants`` are tried as factors, or the end
    of each cell might try every entry.
    """

    def __init__(self, names: dict[int, str], constants: set[int], fits: int) -> None:
        self.names = names
        self.fits = fits
        self.top = max(names)
        self.factors = self._groups(names.keys())
        self.constants = self._groups(constants)

    @staticmethod
    def _groups(factors: Iterable[int]) -> list[tuple[int, tuple[int, ...]]]:
        """Return factors from the largest, by 128, each with twice them multiplied.

        A long number is divided once a group, or the work would not be linear.
        """
        groups = batched(sorted({*factors} - {1}, reverse=True), 128)
        return [(prod(2 * factor for factor in group), group) for group in groups]

    def _digits(self, number: int) -> Iterator[tuple[int, str]]:
        """Yield each odd quotient left by a factor and its least addend, and them."""
        for product, group in self.factors if number > self.top else self.constants:
            rest = number % product
            for factor in group:
                # An odd quotient fixes the number modulo twice the factor.
                first = (rest % (2 * factor) - factor) % (2 * factor)
                for addend in range(first, min(number, self.top + 1), 2 * factor):
                    if addend in self.names:
                        line = f"{self.names[factor]} x+{self.names[addend]}"
                        yield (number - addend) // factor, line
                        break

    def _next(self, number: int) -> int:
        """Return what the first digit leaves of ``number``, zero if it has a name."""
        return 0 if number in self.names else next(self._digits(number))[0]

    def lines(self, target: str, number: int) -> list[str]:
        """Set ``target``, odd or zero, to ``number``; 2 x + 1 or 3 always fits.

        Of the first few digits it takes the one that leaves least after the next.
        """
        steps = []
        while number not in self.names:
            digits = islice(self._digits(number), self.fits)
            number, line = min(digits, key=lambda digit: self._next(digit[0]))
            steps.append(f"{target}={line}")
        return [f"{target}=z x+{self.names[number]}", *reversed(steps)]


def _base(bits: int, cells: int) -> int:
    """Return the odd line the constants' loop follows, or 0 where arrays do not pay.

    It grows with the ``bits`` to spell, and the constants reach ``2 cells + 1``.
    """
    if bits < 512:
        return 0
    return max(min(_MOST, 2 * bits.bit_length() - 17), (2 * cells + 11) // 13 | 1)


def _constants(out: _Lines, base: int) -> tuple[list[int], int, int]:
    """Name the odd numbers over ``base`` by lines run twice.

    Return them, a step and a first value.  Every register is ``p``, one, after a
    first pass, and 2 over the last after the second; ``g`` jumps to ``base`` and
    then to its own line.
    """
    small = [line for value, line in _EVEN.items() if value > base]
    odd = [base + 2 * at for at in range(1, _PASS * base - 4 - len(small))]
    # A step that shares a small factor with every factor leaves digits that never fit.
    used = odd[: _PASS * _MOST - 4]
    top, even = used[-1], base - 1
    other = next(value for value in reversed(used) if gcd((top + value) // 2, 210) == 1)
    lines = [
        f"p=k{even} x+k1",
        f"k{odd[0]}=k2 x+p",
        *(f"k{value}=k2 x+k{last}" for last, value in pairwise(odd)),
        f"k{top + other}=k{top} x+k{other}",
        f"V=k{even} x+k{top}",
        *small,
        f"g=k{_PASS} x+k{base}",
        "lineNumber=z x+g",
    ]
    out.own |= dict(enumerate(lines, base + 1))
    out.known |= {*odd, top + other, *_EVEN}
    out.add(out.spare.pop(), f"V=k{top} x+k{even}")
    return used, top + other, top * (top + even) + even


def _fill(out: _Lines, base: int) -> dict[int, str]:
    """Add the loops naming constants and filling arrays; return entries by value.

    The second meets each odd index ``U`` twice, first with ``g`` one, and ``V``
    goes up a step an index.  ``c[U]=c x+V`` sets ``V`` and then ``V (c + 1)``, odd
    for an even ``c``.  Half the entries are to be odd, so other lines add ``A[U]``,
    ``V`` and then ``2 V``, for ``V (c + 2)``.  The last constant ends the loop.  The
    registers are left odd or zero.
    """
    odd, step, first = _constants(out, base)
    base = min(base, _MOST)
    *indices, last = [*range(1, base + 1, 2), *odd]
    # Not the step or 2: the loop reads both at index 1, which must stay zero.
    even = range(4, max(base, _PASS + 1), 2)
    half = 5 * (base - 1) // 2
    doubled = odd[: half - len(even)]
    factors = [*even, *odd[-half:]]
    lines = [
        "A[U]=k1 x+V",
        *(f"k{factor}[U]=k{factor} x+V" for factor in factors),
        *(f"k{factor}[U]=k{factor} x+A[U]" for factor in doubled),
        "U=k1 x+k2[g]",
        f"V=k1 x+k{step}[g]",
        "g=negativeOne x+k1",
        "t=z x+e[U]",
        "lineNumber=k1 x+Q[t]",
    ]
    out.constant(len(lines))
    out.add(f"e[k{last}]=z x+k1", "Q=z x+negativeOne", f"Q=k{len(lines)} x+z")
    out.add("U=z x+k1", "g=z x+k1")
    out.jumping(lines)
    entries = {}
    for index in indices:
        value = first + index // 2 * step
        entries[2 * value] = f"A[k{index}]"
        entries |= {value * (c + 1): f"k{c}[k{index}]" for c in factors}
        entries |= {value * (c + 2): f"k{c}[k{index}]" for c in doubled}
    return entries


def quotient_cells(table: str, total: int, inputs: list[int]) -> str:
    """Return the program for ``table``, read at ``inputs`` of the ``total``.

    It needs three inputs: a cell of four rows can begin with the loop's last index.
    """
    low = cell_bits(len(inputs))
    high = len(inputs) - low
    rows = 1 << low
    cells = [
        int(_TOP + table[at : at + rows] + "1", 2) for at in range(0, len(table), rows)
    ]
    uses = Counter(cells)

    # Cell k of the table is at index 2 k + 3, a constant from before the loop.
    base = _base(len(uses) * rows, 1 << high)
    start = (_PASS + 1) * base + 5 if base else max(20, (2 << high) + 6)
    spare = [*_DIGITS, *["s=z x+k3"] * bool(high)][::-1]
    out = _Lines(start, base or start - len(_FIRST), spare)
    entries = _fill(out, base) if base else {}
    out.name("r", start)
    speller = _Speller(
        entries | {value: f"k{value}" for value in out.known},
        set(out.known),
        _FITS if base else 1,
    )

    names: dict[int, str] = {}
    lines: list[str] = []
    for at, cell in enumerate(cells):
        if cell not in names:
            names[cell] = f"u{len(names)}" if uses[cell] > 1 else "t"
            lines += speller.lines(names[cell], cell)
        if high:
            lines.append(f"B[k{2 * at + 3}]=z x+{names[cell]}")
    # The loop ends at 2 rows + 5, eight times an odd number and 13.
    mark = rows // 4 - 1
    ahead = range(len(out.found) + 1, len(out.found) + len(lines) + 1)
    for value in {_ASCII_ZERO, mark} - out.known - out.own.keys():
        if value in ahead:
            out.capture(value)
    out.add(*lines, *reversed(out.spare))
    for value in (mark, 8, 13, _ASCII_ZERO):
        out.constant(value)
    out.add(f"e=z x+k{mark}")
    out.add("e=k8 x+k13", "E[e]=z x+k1")
    rank = {position: at for at, position in enumerate(inputs)}
    for at in range(total):
        target = "s" if rank.get(at, high) < high else "i"
        out.add(f"{target}=k2 x+D[input]" if at in rank else "p=z x+input")
    out.add("j=z x+i", "j=k1 x+k2", f"P[i]=z x+{'B[s]' if high else 't'}")
    out.jumping(["lineNumber=z x+r"])
    out.add(*[_PAD] * (out.end - len(out.found)))
    return named(
        "\n".join(
            line if line.endswith("PRINT.") else f"{line},NOT PRINT."
            for line in out.found
        ),
        _TAKEN,
    )


def pooled_cell(table: str, total: int, inputs: list[int]) -> str:
    """Return the program for a table of one cell, its names after the setup.

    The loop follows line 8, so lines 1 to 4 name its step and its exit's 4; the
    setup and the reads come next, and :data:`_POOL` lines after them name their
    own numbers.  The same names are then worth some 38 to 50, not 1 to 16, and a
    digit carries about two bits more (random n=8: 0.868).
    """
    rows = 1 << len(inputs)
    out = _Lines(8, 4, [])
    out.name("r", 8)
    out.add(*_DIGITS)
    for at in range(total):
        out.add("i=k2 x+D[input]" if at in inputs else "p=z x+input")
    out.add("j=z x+i", "j=k1 x+k2")
    free = (v for v in count(len(out.found) + 1) if v not in out.own)
    for value in islice(free, _POOL):
        out.capture(value)
    out.add()
    out.constant(_ASCII_ZERO)
    speller = _Speller({v: f"k{v}" for v in out.known}, set(out.known), _FITS)
    out.add(*speller.lines("t", int(_TOP + table + "1", 2)))
    out.add(*speller.lines("e", 2 * rows + 5), "E[e]=z x+k1", "P[i]=z x+t")
    out.jumping(["lineNumber=z x+r"])
    out.add(*[_PAD] * (out.end - len(out.found)))
    return named(
        "\n".join(
            line if line.endswith("PRINT.") else f"{line},NOT PRINT."
            for line in out.found
        ),
        _TAKEN,
    )
