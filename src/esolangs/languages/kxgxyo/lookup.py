"""kxgxyo stored lookup: the table is pushed first and the inputs dig into it.

The first ``p`` inputs count ``c`` up as a binary number.  The table's entries
lie in groups of ``2^q`` over one closing number that makes the group sum to
-1, so a pass that adds a whole group to ``c`` (``z x x .. x r``) both discards
the group and takes one off ``c``: no swap is needed to hold a counter above
the entries it drops.  Each of the next ``q`` inputs ``b`` halves the group,
dropping the upper half if 1 (``a k -48 x z o .. o k 0 r x``).  A character
is 48 plus its bit; where inputs add up, one constant takes off all their 48s.

An entry answers the last ``m`` inputs: it is where its ``2^m`` bits start in
a de Bruijn string, so those inputs add their own number to it and leave the
position of the answer.  A nested countdown reads that position: rung ``j`` is
left, on a zero, by position ``j``, which then falls out through the shallower
rungs and meets the first answer written after one.  An answer is therefore
written once a run of equal bits, at the run's first position.

A table of a weighted sum of its inputs adds them up instead and hands the
countdown its answers by sum.

Every ``x`` after a zero test adds the zero the test left, so this route needs
the interpreter's peeking ``z``.

Size:
    At most 5 chars an entry at m = 2 and 6 at m = 3, four and eight rows
    each, and 2 for a repeat of the entry before; 2^p closing numbers; about
    4 * 2^q chars that discard; and a countdown of 80, 320 or 4,700 chars.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    input_weights,
    signed_sums,
    split_tables,
)

#: Entries of 2^4 rows would need a 65,551-rung countdown.
_WIDEST = 3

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


def _weighted_sum(weights: Sequence[int], start: int) -> str:
    """Read every input and leave the sum of ``weights`` over the ones.

    Neighbours of one weight are added before they are multiplied.  A
    negative weight is added under a one's test, which a pushed 0 then ends.
    A character is 48 plus its bit, so the sum begins at ``start`` less 48 a
    unit of positive weight.
    """
    start -= _ZERO * sum(max(weight, 0) for weight in weights)
    out = [f"k {start}"]
    for weight, run in groupby(weights):
        size = len(list(run))
        if not weight:
            out += ["a o"] * size
        elif weight < 0:
            out += [f"a {_shift(-_ZERO)} z o k {weight} x k 0 r o"] * size
        elif weight == 1:
            out += ["a x"] * size
        else:
            out += ["a", *["a x"] * (size - 1), *_times(weight), "x"]
    return " ".join(out)


def _entries(table: str, m: int) -> tuple[list[int], str]:
    """Return each 2^m-bit word's position, and the tokens that answer it."""
    if m == 0:
        return list(map(int, table)), "k 48 x g y z r"
    width = 1 << m
    string = de_bruijn(width)
    at = {string[i : i + width]: i for i in range(len(string) - width + 1)}
    entries = [at[table[i : i + width]] for i in range(0, len(table), width)]
    return entries, _countdown(string[: max(entries) + width])


def _program(
    entries: list[int], answer: str, weights: tuple[int, ...], q: int, m: int
) -> str:
    """Spell the route; ``weights`` is zero at each ignored input."""
    essential = [i for i, weight in enumerate(weights) if weight]
    p = len(essential) - q - m
    group = 1 << q
    out: list[str] = []
    last: int | None = None
    for start in range(len(entries) - group, -1, -group):
        chunk = entries[start : start + group]
        # The closing number lies deepest, so it is the last one added.
        for value in ([-1 - sum(chunk)] if p else []) + chunk[::-1]:
            out.append("g" if value == last else f"k {value}")
            last = value
    rank = 0
    for weight in weights:
        if not weight:
            out.append("a o")
            continue
        if rank < p:
            out.append("a" if rank == 0 else "g x a x")
            if rank == p - 1:
                # Each read added 48, doubled with the bits after it.
                out.append(_shift(-_ZERO * ((1 << p) - 1)))
                out.append("z" + " x" * (group + 1) + " r x")
        elif rank < p + q:
            # The bit itself goes with the half it drops.
            half = 1 << (p + q - 1 - rank)
            out.append(f"a {_shift(-_ZERO)} z" + " o" * (half + 1) + " k 0 r x")
        else:
            out.append("a" + " g x" * (p + q + m - 1 - rank) + " x")
        rank += 1
    if m:
        out.append(_shift(-_ZERO * ((1 << m) - 1)))
    return " ".join([*out, answer])


def _added(string: str) -> str:
    """Add ``string[s]``, for the position ``s`` on top, to the value below it.

    :func:`_countdown`'s rungs, but leaving on a zero top every answer at or
    before ``s`` is met: each pops the top, adds its run's change from the
    last one and pushes the zero back, so the changes sum to ``string[s]``.
    """
    top = len(string) - 1
    while top and string[top - 1] == string[top]:
        top -= 1

    def change(j: int) -> list[str]:
        by = int(string[j]) - (int(string[j - 1]) if j else 0)
        return [f"o k {by} x k 0"] if by else []

    out = ["z k -1 x"] * top + change(top)
    for j in range(top - 1, -1, -1):
        out.append("r")
        if j == 0 or string[j] != string[j - 1]:
            out += change(j)
    return " ".join([*out, "o"])


def _split(truth_table: str, n: int) -> list[str]:
    """Return the lookups of two halves in turn.

    The second table's entries are pushed first; the countdown of the first
    leaves its bit above them and nothing else, and ``k 48 x`` makes of it
    the character the second lookup's first read would have pushed.
    """
    programs = []
    for m, bits, joined in split_tables(truth_table, n):
        weights, table = input_weights(bits, m)
        finds = [
            f"k 0 {_weighted_sum(found.weights, -found.low)} {_added(found.outputs)}"
            for found in (
                SignedSum(weights, 0, table),
                *signed_sums(WeightedLookup(weights, table)),
            )
        ]
        find = min(finds, key=len)
        later = [
            program.split(" a ", 1)
            for program in _dug(input_weights(joined, n - m + 1))
        ]
        programs += [f"{pushes} {find} k 48 x {rest}" for pushes, rest in later]
    return programs


def _dug(lookup: WeightedLookup) -> list[str]:
    """Return the stored lookups of a table of two or more read inputs."""
    weights, table = lookup
    u = sum(map(bool, weights))
    programs = []
    for m in range(min(_WIDEST, u - 1) + 1) if u else ():
        entries, answer = _entries(table, m)
        # A closing number costs ~7 chars and a group's entry ~4 to discard.
        middle = (u - m + 1) // 2
        programs += [
            _program(entries, answer, tuple(weights), q, m)
            for q in range(max(0, middle - 1), min(u - m, middle + 1) + 1)
        ]
    return programs


def lookup_kxgxyo(truth_table: str) -> str | None:
    """Return the shortest lookup over entry widths, None on a constant table."""
    n = len(truth_table).bit_length() - 1
    weights, table = input_weights(truth_table, n)
    programs = _dug(WeightedLookup(weights, table)) + _split(truth_table, n)
    # Interchangeable inputs add up, and the countdown reads the answers by
    # sum: at n=12 majority 1,779 -> 157 chars, two classes of six 2,475 -> 819.
    programs += [
        f"{_weighted_sum(summed.weights, -summed.low)} {_countdown(summed.outputs)}"
        for summed in signed_sums(WeightedLookup(weights, table))
    ]
    return min(programs, key=len, default=None)
