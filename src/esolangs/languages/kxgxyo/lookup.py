"""kxgxyo lookups: the inputs dig into a stored table, or add up to an answer.

The stored table is pushed first.  The first ``p`` inputs count ``c`` up as a
binary number.  The table's entries lie in groups of ``2^q`` over one closing
number that makes the group sum to -1, so a pass that adds a whole group to
``c`` (``z x x .. x r``) both discards the group and takes one off ``c``: no swap
is needed to hold a counter above the entries it drops.  Each of the next ``q``
inputs ``b`` halves the group, dropping the upper half if 1
(``a k -48 x z o .. o k 0 r x``).  A character is 48 plus its bit; where inputs
add up, one constant takes off all their 48s.

An entry answers the last two inputs: it is where its four bits start in a de
Bruijn string, so those inputs add their own number to it and leave the position
of the answer.  A nested countdown reads that position: rung ``j`` is left, on a
zero, by position ``j``, which then falls out through the shallower rungs and
meets the first answer written after one.  An answer is therefore written once a
run of equal bits, at the run's first position.

A table that few weighted sums decide adds its inputs up instead and hands the
countdown its answers by sum.

Every ``x`` after a zero test adds the zero the test left, so this route needs
the interpreter's peeking ``z``.

Size:
    At most 5 chars an entry of four rows, and 2 for a repeat of the entry
    before; 2^p closing numbers; about 4 * 2^q chars that discard; and a
    countdown of about 320 chars.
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
    """Dig in the stored ``table`` with the inputs ``weights`` marks, four or more."""
    essential = sum(map(bool, weights))
    if essential < 4:
        return None
    # A closing number costs ~7 chars and a group's entry ~4 to discard.
    q = (essential - 1) // 2
    p = essential - q - 2
    group = 1 << q
    string = de_bruijn(4)
    entries = [string.index(table[i : i + 4]) for i in range(0, len(table), 4)]
    out: list[str] = []
    last: int | None = None
    for start in range(len(entries) - group, -1, -group):
        chunk = entries[start : start + group]
        # The closing number lies deepest, so it is the last one added.
        for value in [-1 - sum(chunk), *reversed(chunk)]:
            out.append("g" if value == last else f"k {value}")
            last = value
    rank = 0
    for weight in weights:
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
            out.append("a x" if rank == essential - 1 else "a g x x")
        rank += 1
    out.append(_shift(-_ZERO * 3))
    return " ".join([*out, _countdown(string[: max(entries) + 4])])
