"""kxgxyo lookups: the inputs dig into a stored table, or add up to an answer.

The stored table is pushed first.  The first ``p`` inputs count ``c`` up as a
binary number.  The table's entries lie in groups of ``2^q`` over one closing
number that makes the group sum to -1, so a pass that adds a whole group to
``c`` (``z x x .. x r``) both discards the group and takes one off ``c``: no swap
is needed to hold a counter above the entries it drops.  Each of the next ``q``
inputs ``b`` halves the group, dropping the upper half if 1
(``a k -48 x z o .. o k 0 r x``).  A character is 48 plus its bit; where inputs
add up, one constant takes off all their 48s.

An entry of four rows is the place their bits start at in a de Bruijn circle,
so the last two inputs add their own number to it and leave the place of the
answer, which the countdown below prints.  From about ten inputs an entry of
eight rows is shorter: under 272 it is two places, by its rest by 16 and by 17,
for circles of those lengths; the first of the three inputs picks the circle to
count round (:func:`_ring`).  From about 13 inputs an entry of sixteen rows is
shorter still: one number under 108,528 whose rests by 16, 17, 19 and 21 are the
places of its four rows' windows, and two inputs pick the circle.

A table that few weighted sums decide adds its inputs up instead.  A nested
countdown reads the sum: rung ``j`` is left, on a zero, by sum ``j``, which then
falls out through the shallower rungs and meets the first answer written after
one.  An answer is therefore written once a run of equal bits, at its first sum.

Every ``x`` after a zero test adds the zero the test left, so this route needs
the interpreter's peeking ``z``.

Size:
    At most 5 chars an entry of four rows, 6 of eight or 9 of sixteen, and 2 for a
    repeat of the entry before; 2^p closing numbers; about 4 * 2^q chars that
    discard; and a countdown of about 320 chars, two circles of 390 or four of
    about 1,500 in all.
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


def _dug(weights: Sequence[int], entries: list[int]) -> str:
    """Push ``entries`` and dig down to one with the inputs ``weights`` marks."""
    dug = sum(map(bool, weights))
    # A closing number costs ~7 chars and a group's entry ~4 to discard.
    q = (dug + 1) // 2
    p = dug - q
    group = 1 << q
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
        else:
            # The bit itself goes with the half it drops.
            half = 1 << (dug - 1 - rank)
            out.append(f"a {_shift(-_ZERO)} z" + " o" * (half + 1) + " k 0 r x")
        rank += 1
    return " ".join(out)


def _count_on(weights: Sequence[int], start: int) -> str:
    """Add the last two inputs, as a number, and ``start`` to the place on top."""
    adds = iter(("a g x x", "a x"))
    reads = [next(adds) if weight else "a o" for weight in weights]
    return " ".join([*reads, _shift(start - 3 * _ZERO)])


def _circles() -> tuple[str, str]:
    """Return de Bruijn circles of 16 and 17 bits, holding every four rows."""
    string = de_bruijn(4)[:16]
    # One longer run of a bit keeps every window in a circle of 17.
    return string, "0" + string


def _places(circle: str, table: str, at: int, step: int) -> list[int]:
    """Return where each ``step`` rows' four from ``at`` start in ``circle``."""
    wound = circle + circle[:3]
    return [wound.index(table[i : i + 4]) for i in range(at, len(table), step)]


def four_rows(weights: Sequence[int], table: str) -> str | None:
    """Look ``table`` up in entries of four rows; None under four inputs."""
    marked = [at for at, weight in enumerate(weights) if weight]
    if len(marked) < 4:
        return None
    circle, _ = _circles()
    split = marked[-2]
    entries = _places(circle, table, 0, 4)
    answer = _countdown(circle + circle[:3])
    return f"{_dug(weights[:split], entries)} {_count_on(weights[split:], 0)} {answer}"


def eight_rows(weights: Sequence[int], table: str) -> str | None:
    """Look ``table`` up in entries of eight rows; None under five inputs."""
    marked = [at for at, weight in enumerate(weights) if weight]
    if len(marked) < 5:
        return None
    circles = _circles()
    # The first four rows' place by 16 and the others' by 17.
    places = (_places(circle, table, 4 * k, 8) for k, circle in enumerate(circles))
    entries = [(17 * a - 16 * b) % 272 for a, b in zip(*places, strict=True)]
    split = marked[-3]
    # The last two inputs are read within either ring's branch.
    later = _count_on(weights[split + 1 :], 1)
    zero, one = (f"{later} {_ring(circle)}" for circle in circles)
    pick = f"a {_shift(-_ZERO)} z o {one} r o {zero}"
    return f"{_dug(weights[:split], entries)} {pick}"


#: The circles of sixteen rows an entry: coprime, each at least 16 long.
_MODULI = (16, 17, 19, 21)


def sixteen_rows(weights: Sequence[int], table: str) -> str | None:
    """Look ``table`` up in entries of sixteen rows; None under twelve inputs.

    An entry is the one number whose rest by each of :data:`_MODULI` is its
    four rows' place in that circle (Chinese remainders).
    """
    marked = [at for at, weight in enumerate(weights) if weight]
    # Its circles cost some 720 chars over eight rows', and its entries save
    # about 0.19 a row: it won on none of 36 random tables at n=9 to 11 and on
    # 6 of 12 at n=12 (2026-12-27).  Each row runs 6,800 ring rounds.
    if len(marked) < 12:
        return None
    string = _circles()[0]
    # A longer run of zeros keeps every window in a longer circle.
    circles = ["0" * (length - 16) + string for length in _MODULI]
    places = (_places(circle, table, 4 * k, 16) for k, circle in enumerate(circles))
    product = 1
    for length in _MODULI:
        product *= length
    units = [product // m * pow(product // m, -1, m) for m in _MODULI]
    entries = [
        sum(p * unit for p, unit in zip(at, units, strict=True)) % product
        for at in zip(*places, strict=True)
    ]
    first, second = marked[-4], marked[-3]
    later = _count_on(weights[second + 1 :], 1)
    rings = [f"{later} {_ring(circle)}" for circle in circles]
    skip = "a o " * (second - first - 1)

    def pick(zero: str, one: str) -> str:
        return f"a {_shift(-_ZERO)} z o {one} r o {zero}"

    return (
        f"{_dug(weights[:first], entries)} "
        f"{pick(skip + pick(rings[0], rings[1]), skip + pick(rings[2], rings[3]))}"
    )
