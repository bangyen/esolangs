"""Shakespeare's walk of a state machine: a scene that repeats for every input.

Ajax holds the state's number ``s``, Ford the inputs left.  An input stacks
Ford's count on himself, reads its bit ``b`` in its place and adds ``2 s``; the
next states are pushed on Ajax, entry ``2 s + b`` being that far from the top,
and popped as Ford counts down past zero.  Then Ford recalls his count.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Iterator, Sequence
from functools import cache

from esolangs.generation.machine import Machine, pairs
from esolangs.languages.shakespeare.stored import power

_LISTEN = "Listen to your heart."


@cache
def _noun(value: int) -> str:
    """Spell a small number: a power of two, a sum with one, or doubled."""
    if value == 0:
        return "zero"
    if value & (value - 1) == 0:
        return power(value.bit_length() - 1)
    spellings = [f"the sum of joy and {_noun(value - 1)}"]
    if value % 2 == 0:
        spellings.append(f"twice {_noun(value // 2)}")
    low = value & -value
    if low > 1:
        spellings.append(f"the sum of {_noun(low)} and {_noun(value - low)}")
    return min(spellings, key=len)


def _codes(uses: Counter[int | None], parts: list[int]) -> list[int]:
    """Number the states by ``parts``, which says what part of the range each takes.

    Of each part the state most moves reach takes the shortest number.
    """
    codes = [0] * len(parts)
    taken = 0
    for part in sorted(set(parts)):
        members = [state for state, at in enumerate(parts) if at == part]
        numbers = range(taken, taken + len(members))
        taken += len(members)
        ranked = sorted(members, key=lambda state: -uses[state])
        shortest = sorted(numbers, key=lambda code: len(_noun(code)))
        for state, code in zip(ranked, shortest, strict=True):
            codes[state] = code
    return codes


def _answer(first: int, ended: int, *, last: bool) -> str:
    """Print ``last`` for a state from ``first`` up to ``ended``, else its converse."""
    if last and first == 1:
        return "" if ended == 2 else "Are you better than zero?If so,you are joy."
    if last and ended <= 2 * first:
        return f"You are the quotient between you and {_noun(first)}."
    if first == 1:
        return "You are the quotient between joy and the sum of you and joy."
    low, high = ("zero", "joy") if last else ("joy", "zero")
    ask = f"Are you worse than {_noun(first)}?"
    return f"{ask}If so,you are {low}.If not,you are {high}."


def _skips(kept: Sequence[int]) -> str:
    """Read past the ignored inputs before a kept one, by the inputs left.

    The fewest left are asked first: a bit read past equals no greater count.
    """
    asks = []
    for left, (before, at) in enumerate(
        zip(reversed(kept[:-1]), reversed(kept[1:]), strict=True), 1
    ):
        if gap := at - before - 1:
            listens = f"If so,{_LISTEN[0].lower()}{_LISTEN[1:]}" * gap
            asks.append(f"Are you as good as {_noun(left)}?{listens}")
    return "".join(asks)


def _numbered(
    answers: Sequence[bool | None], uses: Counter[int | None]
) -> Iterator[tuple[list[int], str]]:
    """Yield numberings with each answer's states last, and what prints them.

    States that no run ends in join those or follow them.
    """
    for last, spare in itertools.product((True, False), (1, 2)):
        parts = [spare if a is None else int(a == last) for a in answers]
        ended = len(parts) - parts.count(2)
        yield _codes(uses, parts), _answer(parts.count(0), ended, last=last)


def halves_plays(found: Machine, n: int, head: str) -> list[str]:
    """Return the walk over two halves in step, the first one read whole.

    Ajax stacks its inputs and hands them to Ford, whose stack then has the
    first on top and a 2 under the last, which ends the walk.  A round recalls
    one, reads one, and takes entry ``4 s + 2 a + b``.
    """
    paired = pairs(found)
    held = "Ajax:Remember old joy.Ford:" + f"{_LISTEN}Remember you." * (n // 2 - 1)
    held += (
        _LISTEN + "Ajax:Remember I." + "Ford:Recall I.Ajax:Remember I." * (n // 2 - 1)
    )
    plays = []
    uses: Counter[int | None] = Counter(
        to for first in paired.moves for half in first for to in half
    )
    for codes, answer in _numbered(paired.answers, uses):
        order = sorted(range(len(codes)), key=codes.__getitem__)
        entries = [
            _noun(codes[half[state]])
            for state in order
            for first in paired.moves
            for half in first
        ]
        plays.append(
            f"{head}{held}Ford:You are {_noun(codes[0])}."
            + "Scene II:a.Ajax:Recall I.Are you better than joy?"
            + "If so,let us proceed to scene IV."
            + "Ford:You are the sum of I and twice you."
            + f"Ajax:{_LISTEN}You are the sum of you and twice I.Ford:"
            + "".join(f"Remember {entry}." for entry in reversed(entries))
            + "Scene III:a.Ford:Recall I.Ajax:You are the difference between you"
            + " and joy.Are you worse than zero?If not,let us return to scene III."
            + f"Let us return to scene II.Scene IV:a.Ford:{answer}Open your heart."
        )
    return plays


def walk_plays(found: Machine, n: int, kept: Sequence[int], head: str) -> list[str]:
    """Return the walk with each answer's states numbered last.

    ``found`` reads the inputs in ``kept`` alone; every input is read in order.
    """
    states = len(found.answers)
    plays = []
    uses = Counter(to for half in found.moves for to in half)
    for codes, answer in _numbered(found.answers, uses):
        entries = ["joy"] * (2 * states)
        for bit, moves in enumerate(found.moves):
            for state, to in enumerate(moves):
                if to is not None:
                    entries[2 * codes[state] + bit] = _noun(codes[to])
        start = codes[found.start]
        plays.append(
            f"{head}Ajax:{_LISTEN * kept[0]}You are {_noun(len(kept))}."
            + (f"Ford:You are {_noun(start)}." if start else "")
            + f"Scene II:a.Ajax:Remember you.{_skips(kept)}{_LISTEN}"
            + "You are the sum of you and twice I.Ford:"
            + "".join(f"Remember {entry}." for entry in reversed(entries))
            + "Scene III:a.Ford:Recall I.Ajax:You are the difference between you"
            + " and joy.Are you worse than zero?If not,let us return to scene III."
            + "Recall I.You are the difference between you and joy."
            + "Are you better than zero?If so,let us return to scene II."
            + _LISTEN * (n - 1 - kept[-1])
            + f"Ford:{answer}Open your heart."
        )
    return plays
