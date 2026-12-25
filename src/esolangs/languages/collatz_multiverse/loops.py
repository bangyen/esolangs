"""Collatz Multiverse walk that reads its inputs in a loop.

An unset cell of ``T`` is 0, so ``lineNumber=T[j] x+z`` restarts the program
until a cell of ``T`` is 1, which multiplies the line it is on and falls
through.  Line 1 falls through to the setup while ``l`` is 0 and enters the loop
once the setup has named the line.

A register written every pass stays odd, or its write would halve it: the
counter ``j`` and the state ``r`` step by even numbers.  A line's own number is
the cheapest constant, so a state's code is a line and its cell another.
"""

import re
from typing import NamedTuple

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.machine import Machine
from esolangs.languages.collatz_multiverse._constants import _PAD, named

#: Names the programs spell themselves.
_TAKEN = frozenset("ABTjlqrz")


class _Line(NamedTuple):
    """A setup line, what must be set before it and what it finishes setting."""

    text: str
    gives: str = ""
    needs: tuple[str, ...] = ()

    def ready(self, known: set[str]) -> bool:
        """Whether the lines before set all this one reads."""
        return known.issuperset((*self.needs, *_constants(self.text)))


def _constants(text: str) -> list[str]:
    """Return the constants a line reads."""
    # A target is read only where it is an index.
    return re.findall(r"\bk\d+\b", re.sub(r"^k\d+=", "", text))


class _Setup:
    """Lines put at their own numbers, and the rest between as they get ready."""

    def __init__(self) -> None:
        self.pins: dict[int, _Line] = {}
        self.rest: list[_Line] = []
        self.capture(2)
        # The second write halves the 2.
        self.rest += [_Line("k1=z x+k2", "half"), _Line("k1=z x+z", "k1", ("half",))]

    def capture(self, value: int) -> None:
        """Name a line's own number."""
        self.pins[value] = _Line(f"k{value}=z x+lineNumber", f"k{value}")

    def has(self, value: int) -> bool:
        """Whether some line only names ``value``, its own number."""
        line = self.pins.get(value)
        return value == 1 or (line is not None and line.gives == f"k{value}")

    def constant(self, value: int) -> None:
        """Set ``value`` to ``2 b + d``, with ``b`` odd and ``d`` under 4.

        ``b`` is its own line's number, or named where that line is taken.  "0" is
        ``3 * 15 + 3`` where 15 is free or named: few states end before line 23.
        """
        if self.has(value):
            return
        rest = (value - 2) % 4
        base, factor = (value - rest) // 2, 2
        if value == _ASCII_ZERO and (15 not in self.pins or self.has(15)):
            base, factor, rest = 15, 3, 3
        for extra in {factor, rest} - {0}:
            if not self.has(extra):
                self.capture(extra)
        name = f"k{value}"
        if base in self.pins or base == 1:
            self.constant(base)
            self.rest.append(_Line(f"{name}=z x+k{base}", f"{name} odd"))
        else:
            self.pins[base] = _Line(f"{name}=z x+lineNumber", f"{name} odd")
        addend = f"k{rest}" if rest else "z"
        self.rest.append(_Line(f"{name}=k{factor} x+{addend}", name, (f"{name} odd",)))

    def lines(self) -> list[str]:
        """Return the lines from line 2."""
        found: list[str] = []
        known, rest = set[str](), list(self.rest)
        while rest or len(found) + 1 < max(self.pins):
            line = self.pins.get(len(found) + 2)
            if line is None:
                line = next((line for line in rest if line.ready(known)), None)
                if line is not None:
                    rest.remove(line)
            if line is None and len(found) + 2 > max(self.pins):
                raise AssertionError(f"nothing sets what these read: {rest}")
            if line is not None and not line.ready(known):
                raise AssertionError(f"line {len(found) + 2} reads too early: {line}")
            found.append(line.text if line else _PAD)
            known.add(line.gives if line else "")
        return found


def _looped(setup: _Setup, start: int, body: list[str], n: int) -> str:
    """Return the program running ``body`` ``n`` times from state ``start``.

    ``B`` is 1 at the states that answer 1.
    """
    last = start + 2 * n
    setup.constant(last)
    setup.rest += [_Line(f"T[k{last}]=z x+k1"), _Line(f"j=z x+k{start}")]
    setup.constant(_ASCII_ZERO)
    lines = ["lineNumber=lineNumber x+l", *setup.lines()]
    # A jump halves an even line's number.
    if (len(lines) + len(body)) % 2 == 0:
        lines.append(_PAD)
    lines += ["l=z x+lineNumber", f"r=z x+k{start}", *body]
    lines += ["j=k1 x+k2", "lineNumber=T[j] x+z"]
    text = "".join(f"{line},NOT PRINT.\n" for line in lines)
    return named(f"{text}B[r]=k1 x+k{_ASCII_ZERO},DO PRINT.", _TAKEN)


def looped_walk(found: Machine, n: int) -> str:
    """Return the program walking a machine over the inputs in order.

    State ``s`` of ``m`` is the line ``2 s + 3``, its move on 0 in ``A`` there
    and on 1 in ``A`` ``2 m`` lines later.
    """
    setup = _Setup()
    size = 2 * len(found.answers)
    codes = [2 * state + 3 for state in range(len(found.answers))]
    for value in (*codes, size):
        setup.capture(value)
    zeros, ones = found.moves
    for code, zero, one in zip(codes, zeros, ones, strict=True):
        if one is not None:
            setup.pins[code + size] = _Line(f"A[lineNumber]=z x+k{codes[one]}")
        if zero is not None:
            setup.rest.append(_Line(f"A[k{code}]=z x+k{codes[zero]}"))
    setup.rest += [
        _Line(f"B[k{code}]=z x+k1")
        for code, answer in zip(codes, found.answers, strict=True)
        if answer
    ]
    body = ["q=z x+input", f"q=k{size} x+r", "r=z x+A[q]"]
    return _looped(setup, codes[found.start], body, n)
