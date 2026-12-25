"""Collatz Multiverse cells spelled by quotients and halved whatever their parity.

A cell is the number ``N`` whose bits are its rows.  ``t = a x + b`` run on an odd
``t`` spells ``a t + b``, so ``N`` is spelled backwards from any constants ``a`` and
``b`` that leave an odd quotient.  Both names then carry bits.  Arrays that a
loop fills, a line each, hold enough of them for a line to pass 14 bits
(:func:`_arrays`; n=12 random: 13,025 -> 11,336 chars).

An assignment halves an even value and cannot clear it, so each step of the
reading loop takes fresh cells.  Of ``t`` and ``t - 1`` one is odd: assigning zero
clears that one and halves the other, and their sum is ``t // 2``.
"""

from collections import Counter
from math import isqrt

from esolangs.languages.collatz_multiverse._constants import _PAD, named

#: Names the program spells itself.
_TAKEN = frozenset("AEPQijpstxz")

#: Over a cell's rows: 6, so that no prefix is 3 or the loop's last index.
_TOP = "110"

#: The loop's lines, and where it starts: its jump adds the line before.
_LOOP = (
    "P[j]=z x+k1",
    "P[j]=P[i] x+Q[i]",
    "Q[j]=z x+negativeOne",
    "Q[j]=k1 x+P[j]",
    "P[j]=z x+z",
    "Q[j]=z x+z",
    "i=k1 x+k2",
    "j=k1 x+k2",
    "lineNumber=E[i] x+k6",
)

#: Control falls through the loop once, with k6 still zero and ``E[3]`` one.
#: From then on it jumps back until ``E[i]`` is one, which adds its own number and
#: lands on the last four lines.  ``E[p]`` is one at 0 alone, an odd last ``t``.
_FRAME = (
    "k1=z x+lineNumber",
    "k2=z x+lineNumber",
    "k3=z x+lineNumber",
    "E[k3]=z x+k1",
    "i=z x+k1",
    "j=z x+k3",
    *_LOOP,
    "E=z x+k1",
    "k4=z x+k1",
    "k4=k2 x+k2",
    "k6=z x+k3",
    "k6=k2 x+z",
    "lineNumber=k1 x+k4",
    "p=z x+P[i]",
    "k1=E[p] x+k48,DO PRINT.",
    "z=z x+z",
    "lineNumber=z x+negativeOne",
)


def cell_bits(n: int) -> int:
    """Inputs that pick a row within a cell; spelling stays linear in the table."""
    return min(n, max(9, (n + 6) // 2))


class _Constants:
    """Constants and the lines that build them, two each."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.values = {1, 2, 3, 4, 6}

    def _add(self, value: int, factor: int, base: int, rest: int) -> None:
        addend = f"k{rest}" if rest else "z"
        self.lines += [f"k{value}=z x+k{base}", f"k{value}=k{factor} x+{addend}"]
        self.values.add(value)

    def _from_two(self, value: int) -> bool:
        """Build ``value`` from an odd constant and two others, if any do."""
        for factor in sorted(self.values - {1}, reverse=True):
            base, rest = divmod(value, factor)
            if base % 2 and base in self.values and rest in self.values | {0}:
                self._add(value, factor, base, rest)
                return True
        return False

    def need(self, value: int) -> None:
        """Build ``value``, by halving where no two constants give it."""
        if value in self.values or self._from_two(value):
            return
        rest = (value - 2) % 4
        base = (value - rest) // 2
        self.need(base)
        self._add(value, 2, base, rest)

    def near(self, value: int) -> None:
        """Build the first constant from ``value`` up that two others give."""
        while value not in self.values and not self._from_two(value):
            value += 1


def _spread(bits: int) -> list[int]:
    """Return the constants to spell ``bits`` of cells with, in even ratios.

    ``k`` of them, or their ``k^2`` entries in as many arrays, leave a remainder
    that is one for some factor near ``k^2``.  Each costs two lines, which 256
    bits do not repay.  Counting entries as steps, that is linear.
    """
    if bits < 512:
        return []
    count = 3 * isqrt(bits) // 8
    return [round(5 * count * 2 ** (at / (count - 1))) | at % 2 for at in range(count)]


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


def _arrays(constants: _Constants, count: int) -> tuple[list[str], dict[int, str]]:
    """Return the lines filling ``count`` arrays, and each entry by its value.

    The loop meets each odd index ``v`` twice: ``a[v]=c x+v`` sets ``v`` and
    then ``v (c + 1)``.  ``w1`` tells the visits apart, ``w0`` is ``v`` and the
    last constant ends the loop.  The registers are left odd or zero.
    """
    if not count:
        return [], {}
    body = count + 4
    constants.need(body)
    *indices, last = sorted(value for value in constants.values if value % 2)
    pool = sorted(constants.values)
    factors = [pool[-1 - at * (len(pool) - 6) // count] for at in range(count)]
    lines = [
        f"A[k{last}]=z x+k1",
        "P[k1]=z x+k2",
        "Q=z x+negativeOne",
        f"Q=k{body} x+z",
        "w0=z x+k1",
        *(f"a{at}[w0]=k{factor} x+w0" for at, factor in enumerate(factors)),
        "w0=k1 x+P[w1]",
        "w1=negativeOne x+k1",
        "t=z x+A[w0]",
        "lineNumber=k1 x+Q[t]",
    ]
    entries = {
        index * (factor + 1): f"a{at}[k{index}]"
        for at, factor in enumerate(factors)
        for index in indices
    }
    return lines, entries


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
    # Row r shifts its cell by rows - r: i starts at 3 + 2r and ends here.
    last = 2 * rows + 5
    weights = [
        *(2 << at for at in reversed(range(high))),
        *(2 << at for at in reversed(range(low))),
    ]

    constants = _Constants()
    for value in sorted({48, last, *weights}):
        constants.need(value)
    bits = len(uses) * rows
    spread = _spread(bits)
    for value in spread:
        constants.near(value)
    fill, entries = _arrays(constants, len(spread) if bits >= 1024 else 0)
    speller = _Speller(
        entries | {value: f"k{value}" for value in constants.values}, constants.values
    )
    lines = [*_FRAME, *constants.lines, f"E[k{last}]=z x+k1"]
    # The loop's jump is an assignment too, so it has to stand on an odd line.
    lines += [_PAD] * ((len(lines) + len(fill)) % 2 == 0 and bool(fill)) + fill

    names: dict[int, str] = {}
    if high:
        lines.append("s=z x+k1")
    for at, cell in enumerate(cells):
        if cell not in names:
            names[cell] = f"u{len(names)}" if uses[cell] > 1 else "t"
            lines += speller.lines(names[cell], cell)
        if high:
            lines += ["s=k1 x+k2"] * (at > 0) + [f"A[s]=z x+{names[cell]}"]

    rank = {position: at for at, position in enumerate(inputs)}
    lines += [
        f"w{rank[at]}=z x+input" if at in rank else "p=z x+input" for at in range(total)
    ]
    if high:
        lines.append("s=z x+k1")
    for at, weight in enumerate(weights):
        target = "s" if at < high else "i"
        lines += [f"w{at}=k{weight} x+z", f"{target}=k1 x+w{at}"]
    lines += ["j=z x+i", "j=k1 x+k2", f"P[i]=z x+{'A[s]' if high else 't'}"]
    # A jump is an assignment too, so it has to stand on an odd line.
    lines += [_PAD] * (len(lines) % 2) + ["lineNumber=z x+k6"]
    return named(
        "\n".join(
            line if line.endswith("PRINT.") else f"{line},NOT PRINT." for line in lines
        ),
        _TAKEN,
    )
