"""REFRACTRAN state-machine walk: the moves stand once, and each input scans them.

A step of this language has one predecessor, so where two moves meet the value
must keep which one it took: no loop of a fixed size can walk the inputs.  A
move leaves its state with a power of the mark, a power of its own among the
moves into that state.  Input ``i``'s swaps then trade the power for a prime
of the input's own, which stays, and its two turns leave a token for the bit.
Going back, the token and the state meet their move; ``1/p`` turns the scan
that met none.

In order: the reflector ``1/p``, the bits' stays, the moves, a run of swaps
and two turns an input, ``1/r`` and the states' answers.

Size:
    About 57 characters an input where a state has at most three moves into
    it, and 20 a state.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import NamedTuple

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.machine import Machine
from esolangs.generation.template import TemplateLayout
from esolangs.languages.refractran.bank import primes_through

#: A prime's name: its kind, and the state, bit or input it stands for.
type _Name = tuple[str, int]
_MARK: _Name = ("mark", 0)


class _Row(NamedTuple):
    """A move met going back: ``taken`` becomes ``left`` and ``power`` marks."""

    taken: list[_Name]
    left: list[_Name]
    power: int


def _rows(found: Machine, bits: Sequence[int]) -> list[_Row]:
    """Return the stays, by ``bits``, then the moves.

    The scan goes on forward from a move, so no later one may divide what it
    left: its power is above that of every earlier one into its state.  A stay
    names no state, so the second is above the first.
    """
    states = range(len(found.answers))
    highest = [0] * len(states)
    rows = []
    for power, bit in enumerate(bits, 1):
        stays = [state for state in states if found.moves[bit][state] == state]
        if stays:
            rows.append(_Row([("bit", bit)], [], power))
        for state in stays:
            highest[state] = power
    for bit in (0, 1):
        for state, after in enumerate(found.moves[bit]):
            if after not in (None, state):
                highest[after] += 1
                taken: list[_Name] = [("bit", bit), ("state", state)]
                rows.append(_Row(taken, [("state", after)], highest[after]))
    return rows


def walked(found: Machine, order: Sequence[int], n: int) -> TemplateLayout:
    """Return the shorter walk of ``found`` over the inputs in ``order``."""
    return min(
        (_walked(found, order, n, bits) for bits in ((0, 1), (1, 0))),
        key=lambda layout: len(layout.source),
    )


def _walked(
    found: Machine, order: Sequence[int], n: int, bits: Sequence[int]
) -> TemplateLayout:
    """Return the walk whose stays stand in the order of ``bits``."""
    rows = _rows(found, bits)
    powers = sorted({row.power for row in rows}, reverse=True)
    names: list[tuple[list[_Name], list[_Name]]] = [([], [("lap", 0)])]
    names += [(row.taken, row.left + [_MARK] * row.power) for row in rows]
    for at, i in enumerate(order):
        # The start holds the first turn's token, so nothing swaps for it.  A
        # swap leaves the input before, read by now, once for each power past 1.
        if at:
            names += [
                (
                    [("turn", i), *[("input", order[at - 1])] * (power - 1)],
                    [("due", i)] + [_MARK] * power,
                )
                for power in powers
            ]
        after: list[_Name] = [("due", order[at + 1])] if at + 1 < len(order) else []
        names += [
            ([("bit", 1), *after], [("turn", i), ("input", i)]),
            ([("bit", 0), *after], [("turn", i)]),
        ]
    names.append(([], [("end", 0)]))
    zeros = [
        state for state, answer in enumerate(found.answers) if answer is not None
        and not answer
    ]  # fmt: skip
    start: list[_Name] = [("state", found.start), ("turn", order[0])]

    # The primes named most are the smallest.
    uses = Counter(name for pair in names for side in pair for name in side)
    uses.update([*start, *(("state", state) for state in zeros)])
    uses.update(("input", i) for i in range(n))
    rank = len(uses) + 1
    primes = primes_through(2 * rank * (rank.bit_length() + 1))[1:]
    prime = {name: primes[at] for at, (name, _) in enumerate(uses.most_common())}

    def spelled(side: list[_Name]) -> int:
        value = 1
        for name in side:
            value *= prime[name]
        return value

    fractions = [f"{spelled(over)}/{spelled(under)}" for over, under in names]
    # A 2 makes the value even.  Its power falls, so none divides a later one's.
    fractions += [
        f"{1 << power}/{prime['state', state]}"
        for power, state in zip(range(len(zeros), 0, -1), zeros, strict=True)
    ]
    return fraction_template(
        [prime["input", i] for i in range(n)], fractions, root=str(spelled(start))
    )
