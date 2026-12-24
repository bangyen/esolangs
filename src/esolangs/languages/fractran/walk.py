"""FRACTRAN state-machine walk: one set of fractions moves the state each input.

The state (:mod:`esolangs.generation.machine`) is a prime, or no prime for one
of them.  The start holds a turn, a prime of its own, for every input, and the
fractions list the turns in order: the first left becomes a 5 with its input's
prime, else a 3.  The moves come before the turns and take the 3 or the 5, so
an input is done before the next turn, two steps each.  Once no turn is left
the state's fraction sets or clears the 2.

Size:
    About 14 characters an input and 16 a state.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from esolangs.generation.fraction_templates import fraction_template
from esolangs.generation.machine import Machine
from esolangs.generation.template import TemplateLayout
from esolangs.languages.fractran.interpreter.index import SMALL_BASE

#: What a turn becomes, by its input.
_READ = (3, 5)


def _times(*primes: int) -> str:
    """Spell a product, as its primes where the index could not factor it."""
    value = 1
    for prime in primes:
        value *= prime
    return str(value) if value <= SMALL_BASE else "*".join(map(str, primes))


def _blanks(found: Machine) -> list[int]:
    """Return the states that may be no prime.

    One's moves come last and catch any state, so where it moves no other may
    stay put: ``7/35`` is ``1/5`` and holds no state.
    """
    return [
        state
        for state in range(len(found.answers))
        if all(
            moves[state] in (None, state)
            or all(after != other for other, after in enumerate(moves))
            for moves in found.moves
        )
    ]


def walked(
    found: Machine, order: Sequence[int], n: int, primes: Sequence[int]
) -> TemplateLayout:
    """Return the shortest walk of ``found`` over the inputs in ``order``."""
    return min(
        (_walked(found, order, n, primes, s) for s in (None, *_blanks(found))),
        key=lambda layout: len(layout.source),
    )


def _walked(
    found: Machine,
    order: Sequence[int],
    n: int,
    primes: Sequence[int],
    blank: int | None,
) -> TemplateLayout:
    """Return the walk whose state ``blank``, if any, is no prime."""
    # A bare ``1/3`` keeps the state.
    moves = [
        (bit, state, after)
        for bit, half in enumerate(found.moves)
        for state, after in enumerate(half)
        if after not in (None, state)
    ]
    moves.sort(key=lambda move: move[1] == blank)
    low = blank is not None and bool(found.answers[blank])
    closing = [
        state
        for state, answer in enumerate(found.answers)
        if answer is not None and state != blank
    ]
    uses = Counter(closing)
    for _, state, after in moves:
        uses[state] += 1
        uses[after] += 1
    del uses[blank]
    # The primes named most are the smallest; a turn is named three times.
    names: dict[tuple[str, int], int] = {("state", s): c for s, c in uses.items()}
    names |= {("turn", i): 3 for i in order}
    names |= {("input", i): 2 for i in range(n)}
    ranked = sorted(names, key=lambda name: -names[name])
    prime = dict(zip(ranked, primes, strict=False))

    def state_prime(state: int) -> list[int]:
        return [] if state == blank else [prime["state", state]]

    fractions = [
        f"{_times(*state_prime(after))}/{_times(_READ[bit], *state_prime(state))}"
        for bit, state, after in moves
    ]
    caught = {bit for bit, state, _ in moves if state == blank}
    fractions += [f"1/{_READ[bit]}" for bit in (0, 1) if bit not in caught]
    for i in order:
        turn = prime["turn", i]
        fractions += [f"5/{_times(turn, prime['input', i])}", f"3/{turn}"]
    for state in closing:
        # The start holds the 2 where the blank state answers 1.
        change = bool(found.answers[state]) - low
        taken = [2] * (change < 0)
        name = _times(*taken, prime["state", state])
        fractions.append(f"{1 + (change > 0)}/{name}")
    fractions += [f"1/{prime['input', i]}" for i in range(n) if i not in order]
    root = [2] * low + state_prime(found.start) + [prime["turn", i] for i in order]
    return fraction_template(
        [prime["input", i] for i in range(n)],
        fractions,
        root="*".join(map(str, root)),
    )
