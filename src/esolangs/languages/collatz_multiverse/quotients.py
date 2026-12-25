"""Collatz Multiverse cells spelled by quotients and halved whatever their parity.

A cell is the number ``N`` whose bits are its rows.  ``t = a x + b`` run on an odd
``t`` spells ``a t + b``, so ``N`` is spelled backwards from any ``a`` and ``b`` that
leave an odd quotient.  Both names then carry bits.  A constant is the number of its
own line, and a loop fills an array a line, named as the constant it multiplies by
(:func:`_fill`; n=12 random 1847: 11,266 -> 10,040 chars).

An assignment halves an even value and cannot clear it, so each step of the
reading loop takes fresh cells.  Of ``t`` and ``t - 1`` one is odd: assigning zero
clears that one and halves the other, and their sum is ``t // 2``.
"""

from collections import Counter
from math import isqrt

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.languages.collatz_multiverse._constants import _PAD, named

#: Names the program spells itself.
_TAKEN = frozenset("ABDEPQUVegijprstxz")

#: Over a cell's rows: 6, so that no prefix is 3 or the loop's last index.
_TOP = "110"

#: How far apart the arrays' indices stand in value.  Any even step from 80 to 100
#: is within 1% at n=10 to 14.  It may not grow with the table: the values would
#: outgrow their number, and a digit try ever more factors.
_STEP = 100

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

    def __init__(self, start: int, spare: list[str]) -> None:
        """Name the numbers up to the loop, which follows line ``start``, an even one.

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
        for value in range(1, start - len(_FIRST) + 1):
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
        rest = (value - 2) % 4
        half = (value - rest) // 2
        self.constant(half)
        self.constant(rest)
        addend = f"k{rest}" if rest else "z"
        self.add(f"{target}=z x+k{half}", f"{target}=k2 x+{addend}")


class _Speller:
    """Spell odd numbers from named values, the largest factor that fits first.

    Under the largest value only ``constants`` are tried as factors, or the end
    of each cell might try every entry.
    """

    def __init__(self, names: dict[int, str], constants: set[int]) -> None:
        self.names = names
        self.factors = sorted(names.keys() - {1}, reverse=True)
        self.constants = sorted(constants - {1}, reverse=True)
        self.top = self.factors[0]

    def _addend(self, factor: int, number: int) -> int | None:
        """Return the least value that leaves an odd quotient, if any does."""
        # An odd quotient fixes the number modulo twice the factor.
        first = (number - factor) % (2 * factor)
        fits = range(first, min(number, self.top + 1), 2 * factor)
        return next((value for value in fits if value in self.names), None)

    def lines(self, target: str, number: int) -> list[str]:
        """Set ``target``, odd or zero, to ``number``; 2 x + 1 or 3 always fits."""
        steps = []
        while number not in self.names:
            factor, addend = next(
                (factor, addend)
                for factor in (self.factors if number > self.top else self.constants)
                if (addend := self._addend(factor, number)) is not None
            )
            steps.append(f"{target}={self.names[factor]} x+{self.names[addend]}")
            number = (number - addend) // factor
        return [f"{target}=z x+{self.names[number]}", *reversed(steps)]


def _arrays(bits: int) -> int:
    """Return how many arrays spell ``bits`` of cells; under 512 repay none.

    About as many constants index them, so they fill in O(bits) steps.
    """
    return isqrt(bits) // 2 if bits >= 512 else 0


def _fill(out: _Lines, count: int) -> dict[int, str]:
    """Add the loop filling ``count`` arrays, and return each entry by its value.

    It meets each odd index ``U`` twice, first with ``g`` one.  ``c[U]=c x+V`` sets
    ``V`` and then ``V (c + 1)``, and ``V`` goes up by :data:`_STEP` an index.  The last
    constant ends the loop.  The registers are left odd or zero.
    """
    out.constant(_STEP)
    pool = sorted(out.known - {2, _STEP})
    *indices, last = (value for value in pool if value % 2)
    factors = pool[-count:]
    lines = [
        *(f"k{factor}[U]=k{factor} x+V" for factor in factors),
        "U=k1 x+k2[g]",
        f"V=k1 x+k{_STEP}[g]",
        "g=negativeOne x+k1",
        "t=z x+A[U]",
        "lineNumber=k1 x+Q[t]",
    ]
    out.constant(len(lines))
    out.add(f"A[k{last}]=z x+k1", "Q=z x+negativeOne", f"Q=k{len(lines)} x+z")
    out.add(*(f"{name}=z x+k1" for name in "UVg"))
    out.jumping(lines)
    return {
        (1 + index // 2 * _STEP) * (factor + 1): f"k{factor}[k{index}]"
        for index in indices
        for factor in factors
    }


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
    bits = len(uses) * rows

    # Cell k of the table is at index 2 k + 3, a constant from before the loop.
    start = max(20, (2 << high) + 6)
    out = _Lines(start, [*_DIGITS, *["s=z x+k3"] * bool(high)][::-1])
    entries: dict[int, str] = {}
    if count := _arrays(bits):
        free = (at for at in range(start, 4 * count + 2 * start) if at not in out.own)
        for _ in range(count + 3 - len(out.known)):
            out.capture(next(free))
        out.add()
        entries = _fill(out, count)
    out.name("r", start)
    speller = _Speller(
        entries | {value: f"k{value}" for value in out.known}, set(out.known)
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
