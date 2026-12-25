"""kxgxyo lookups: the inputs dig into a stored table, or add up to an answer.

The stored table is pushed first.  The first ``p`` inputs count ``c`` up as a
binary number.  The table's entries lie in groups of ``2^q`` over one closing
number that makes the group sum to -1, so a pass that adds a whole group to
``c`` (``z x x .. x r``) both discards the group and takes one off ``c``: no swap
is needed to hold a counter above the entries it drops.  Each of the next ``q``
inputs ``b`` halves the group, dropping the upper half if 1
(``a k -48 x z o .. o k 0 r x``).  A character is 48 plus its bit; where inputs
add up, one constant takes off all their 48s.

An entry answers the last three inputs.  Four rows are the place their bits start
at in a de Bruijn circle, so the last two inputs add their own number to it and
leave the place of the answer.  An entry under 272 holds two places, by its rest
by 16 and by 17, for circles of those lengths; the first of the three inputs
picks the circle to count round (:func:`_ring`).

A table that few weighted sums decide adds its inputs up instead.  A nested
countdown reads the sum: rung ``j`` is left, on a zero, by sum ``j``, which then
falls out through the shallower rungs and meets the first answer written after
one.  An answer is therefore written once a run of equal bits, at its first sum.

Every ``x`` after a zero test adds the zero the test left, so this route needs
the interpreter's peeking ``z``.

Size:
    At most 6 chars an entry of eight rows, and 2 for a repeat of the entry
    before; 2^p closing numbers; about 4 * 2^q chars that discard; and two
    circles of about 390 chars.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import signed_sum

#: An input character's code is this plus its bit.
_ZERO = ord("0")


def _shift(by: int) -> str:
    return f"k {by} x"


def _answer(bit: str) -> str:
    return f"k {48 + int(bit)} g y z r"


def _countdown(string: str) -> str:
    """Print ``string[s]`` for the position ``s`` on top, and spin."""
    top = len(string) - 1
    while top and string[top - 1] == string[top]:
        top -= 1
    out = ["z k -1 x"] * top + [_answer(string[top])]
    for j in range(top - 1, -1, -1):
        out.append("r")
        if j == 0 or string[j] != string[j - 1]:
            out.append(_answer(string[j]))
    return " ".join(out)


def _ring(string: str) -> str:
    """Print ``string`` at the place on top, less one, and spin.

    The place wraps around: a round lays a copy down and takes one off as often as
    ``string`` is long.  A zero leaves the rung it is met on with that copy, not
    0, below, and prints.  A round without one leaves on zeros, which print
    nothing, and goes again on what is left.
    """
    out = ["z g", *["k -1 x z"] * len(string), "k 0 g"]
    for at in reversed(range(len(string))):
        out.append("r")
        if at == 0 or string[at] != string[at - 1]:
            out.append(f"x z k {48 + int(string[at])} y z r r {'k 0' if at else 'o r'}")
    return " ".join(out)


def _times(weight: int) -> list[str]:
    """Multiply the top by ``weight``, doubling and adding a copy kept below."""
    if weight == 1:
        return []
    if weight % 2:
        return ["g", *_times(weight - 1), "x"]
    return [*_times(weight // 2), "g x"]


def weighted_kxgxyo(weights: Sequence[int], table: str) -> str | None:
    """Add up the inputs that ``weights`` marks and answer ``table`` by their sum.

    None where the sums are no fewer than the rows.  A negative weight is added
    under a one's test, which a pushed 0 then ends.  A character is 48 plus its
    bit, so the sum begins 48 a unit of positive weight below its least value's 0.
    """
    if (found := signed_sum(table, sum(map(bool, weights)))) is None:
        return None
    signed = iter(found.weights)
    start = found.low + _ZERO * sum(max(weight, 0) for weight in found.weights)
    out = [f"k {-start}"]
    for marked in weights:
        weight = next(signed) if marked else 0
        if not weight:
            out.append("a o")
        elif weight < 0:
            out.append(f"a {_shift(-_ZERO)} z o k {weight} x k 0 r o")
        else:
            out += ["a", *_times(weight), "x"]
    return " ".join([*out, _countdown(found.outputs)])


def lookup_kxgxyo(weights: Sequence[int], table: str) -> str | None:
    """Dig in the stored ``table`` with the inputs ``weights`` marks, five or more."""
    essential = sum(map(bool, weights))
    if essential < 5:
        return None
    # A closing number costs ~7 chars and a group's entry ~4 to discard.
    q = (essential - 2) // 2
    p = essential - q - 3
    group = 1 << q
    string = de_bruijn(4)[:16]
    # One longer run of a bit keeps every window in a circle of 17.
    circles = string, "0" + string
    places = [(circle + circle[:3]).index for circle in circles]
    entries = [
        # The first four rows' place by 16 and the others' by 17.
        (17 * places[0](table[i : i + 4]) - 16 * places[1](table[i + 4 : i + 8])) % 272
        for i in range(0, len(table), 8)
    ]
    out: list[str] = []
    last: int | None = None
    for start in range(len(entries) - group, -1, -group):
        chunk = entries[start : start + group]
        # The closing number lies deepest, so it is the last one added.
        for value in [-1 - sum(chunk), *reversed(chunk)]:
            out.append("g" if value == last else f"k {value}")
            last = value
    rank = 0
    for at, weight in enumerate(weights):
        if not weight:
            out.append("a o")
            continue
        if rank < p:
            out.append("g x a x" if rank else "a")
            if rank == p - 1:
                # Each read added 48, doubled with the bits after it.
                out.append(_shift(-_ZERO * ((1 << p) - 1)))
                out.append("z" + " x" * (group + 1) + " r x")
        elif rank < p + q:
            # The bit itself goes with the half it drops.
            half = 1 << (p + q - 1 - rank)
            out.append(f"a {_shift(-_ZERO)} z" + " o" * (half + 1) + " k 0 r x")
        else:
            # The last two inputs are read, and added, within either ring's branch.
            adds = iter(("a g x x", "a x"))
            reads = [next(adds) if weight else "a o" for weight in weights[at + 1 :]]
            reads.append(_shift(1 - 3 * _ZERO))
            zero, one = (" ".join([*reads, _ring(circle)]) for circle in circles)
            out.append(f"a {_shift(-_ZERO)} z o {one} r o {zero}")
            break
        rank += 1
    return " ".join(out)
