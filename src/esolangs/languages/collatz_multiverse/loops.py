"""Collatz Multiverse programs that read their inputs in a loop.

An unset cell of ``T`` is 0, so ``lineNumber=T[j] x+z`` restarts the program
until a cell of ``T`` is 1, which multiplies the line it is on and falls
through.  Line 1 falls through to the setup while ``l`` is 0 and enters the loop
once the setup has named the line.

A register written every pass stays odd, or its write would halve it: the
counter ``j`` and the state ``r`` step by even numbers.  A line's own number is
the cheapest constant, so a state's code is a line and its cell another.
"""

import re
from collections.abc import Iterator
from typing import NamedTuple

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.machine import Machine
from esolangs.languages.collatz_multiverse.horner import named

#: Names the programs spell themselves.
_TAKEN = frozenset("ABDTjlqrz")
_PAD = "z=z x+z"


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

    def constant(self, value: int) -> None:
        """Set ``value = b c + d``: ``b`` an odd line, ``c`` and ``d`` named.

        A line more names one of the two where none fit.
        """
        have = {at for at, line in self.pins.items() if line.gives == f"k{at}"}
        if value in have:
            return
        have |= {0, 1}
        free = [at for at in range(3, value) if at not in self.pins]
        # The last line, padded or not: this constant takes two.
        lines = max(*self.pins, len(self.pins) + len(self.rest) + 3)
        spelled = [
            (max(b, c, d, lines + len({c, d} - have)), b, c, d)
            for b in free
            if b % 2
            for c in have.union(free) - {0, b}
            if (d := value - b * c) in have or (d in free and d != b)
            if len({c, d} - have) < 2
        ]
        name = f"k{value}"
        if not spelled:
            # Each further write halves an even line's number.
            at = value
            while at in self.pins:
                at *= 2
            halvings = (at // value).bit_length() - 1
            gives = [f"{name} odd"] * halvings + [name]
            self.pins[at] = _Line(f"{name}=z x+lineNumber", gives[0])
            for gave in range(halvings):
                last = _Line(f"{name}=z x+z", gives[gave + 1], (gives[gave],))
                self.rest.append(last)
            return
        *_, b, c, d = min(spelled)
        for extra in {c, d} - have:
            self.capture(extra)
        self.pins[b] = _Line(f"{name}=z x+lineNumber", f"{name} odd")
        addend = f"k{d}" if d else "z"
        self.rest.append(_Line(f"{name}=k{c} x+{addend}", name, (f"{name} odd",)))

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


def _looped(
    setup: _Setup, start: int, body: list[str], n: int, *, inverted: bool
) -> Iterator[str]:
    """Yield the program running ``body`` ``n`` times from state ``start``.

    ``B`` at the state left marks an answer unlike the others.  The cell that
    ends the loop is written on its own line, or by a constant for its index.
    """
    codes = [at for at, line in setup.pins.items() if at % 2 and line.gives == f"k{at}"]
    after = [at for at in codes if at + 2 * n not in setup.pins]
    for own in (True, False) if after else (False,):
        laid = _Setup()
        laid.pins, laid.rest = dict(setup.pins), list(setup.rest)
        first = codes[0]
        if own:
            first = after[0]
            laid.pins[first + 2 * n] = _Line("T[lineNumber]=z x+k1")
        else:
            laid.constant(first + 2 * n)
            laid.rest.append(_Line(f"T[k{first + 2 * n}]=z x+k1"))
        laid.rest.append(_Line(f"j=z x+k{first}"))
        laid.constant(_ASCII_ZERO + inverted)
        lines = ["lineNumber=lineNumber x+l", *laid.lines()]
        # A jump halves an even line's number.
        if (len(lines) + len(body)) % 2 == 0:
            lines.append(_PAD)
        lines += ["l=z x+lineNumber", f"r=z x+k{start}", *body]
        lines += ["j=k1 x+k2", "lineNumber=T[j] x+z"]
        text = "".join(f"{line},NOT PRINT.\n" for line in lines)
        sign = "negativeOne" if inverted else "k1"
        text += f"B[r]={sign} x+k{_ASCII_ZERO + inverted},DO PRINT."
        yield named(text, _TAKEN)


def looped_walk(found: Machine, n: int) -> Iterator[str]:
    """Yield the programs walking a machine over the inputs in order.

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
    inverted = found.answers.count(True) > found.answers.count(False)
    setup.rest += [
        _Line(f"B[k{code}]=z x+k1")
        for code, answer in zip(codes, found.answers, strict=True)
        if answer is not None and answer is not inverted
    ]
    body = ["q=z x+input", f"q=k{size} x+r", "r=z x+A[q]"]
    yield from _looped(setup, codes[found.start], body, n, inverted=inverted)


def looped_count(counts: str) -> Iterator[str]:
    """Yield the programs adding 2 to the state a set input; ``counts`` answers."""
    # The lines before it finish k1, which every cell's line reads.
    start = 5
    body = ["q=z x+input", "r=k1 x+D[q]"]
    # Cells for the low counts may end sooner than fewer for the high ones.
    for inverted in (False, True):
        setup = _Setup()
        setup.capture(start)
        setup.pins |= dict(zip((3, 4), setup.rest, strict=True))
        setup.rest = [_Line("D[k1]=z x+k2")]
        for count, answer in enumerate(counts):
            if (answer == "1") is inverted:
                continue
            if count:
                setup.pins[start + 2 * count] = _Line("B[lineNumber]=z x+k1")
            else:
                setup.rest.append(_Line(f"B[k{start}]=z x+k1"))
        yield from _looped(setup, start, body, len(counts) - 1, inverted=inverted)
