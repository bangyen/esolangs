"""Shakespeare's walk of a state machine: a scene that repeats for every input.

Ajax holds the state's number ``s``, Ford the inputs left.  An input stacks
Ford's count on himself, reads its bit ``b`` in its place and adds ``2 s``; the
next states are pushed on Ajax, entry ``2 s + b`` being that far from the top,
and popped as Ford counts down past zero.  Then Ford recalls his count.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.machine import Machine, stays
from esolangs.languages.shakespeare.stored import LISTEN, noun


def _numbered(answers: Sequence[bool | None]) -> tuple[list[int], str]:
    """Number the states that answer 1 first; return what prints an answer too."""
    order = sorted(range(len(answers)), key=lambda state: not answers[state])
    ask = f"Are you worse than {noun(answers.count(True))}?"
    print_ = f"{ask}If so,you are joy.If not,you are zero.Open your heart."
    return [order.index(state) for state in range(len(order))], print_


def _skips(kept: Sequence[int]) -> str:
    """Read past the ignored inputs before a kept one, by the inputs left.

    The fewest left are asked first: a bit read past equals no greater count.
    """
    asks = []
    for left, (before, at) in enumerate(
        zip(reversed(kept[:-1]), reversed(kept[1:]), strict=True), 1
    ):
        if gap := at - before - 1:
            listens = f"If so,{LISTEN[0].lower()}{LISTEN[1:]}" * gap
            asks.append(f"Are you as good as {noun(left)}?{listens}")
    return "".join(asks)


def halves_play(found: Machine, n: int, head: str) -> str:
    """Return the walk over two halves in step, the first one read whole.

    Ajax stacks its inputs and hands them to Ford, whose stack then has the
    first on top and a 2 under the last, which ends the walk.  A round recalls
    one, reads one, and takes entry ``4 s + 2 a + b``.
    """
    moves = stays(found)
    codes, answer = _numbered(found.answers)
    order = sorted(range(len(codes)), key=codes.__getitem__)
    entries = [noun(codes[half[state]]) for state in order for half in moves]
    half = n // 2
    return (
        f"{head}Ajax:Remember old joy.Ford:"
        + f"{LISTEN}Remember you." * (half - 1)
        + f"{LISTEN}Ajax:Remember I."
        + "Ford:Recall I.Ajax:Remember I." * (half - 1)
        + f"Ford:You are {noun(codes[0])}."
        + "Scene II:a.Ajax:Recall I.Are you better than joy?"
        + "If so,let us proceed to scene IV."
        + "Ford:You are the sum of I and twice you."
        + f"Ajax:{LISTEN}You are the sum of you and twice I.Ford:"
        + _take(entries)
        + f"Let us return to scene II.Scene IV:a.Ford:{answer}"
    )


def _take(entries: Sequence[str]) -> str:
    """Leave the entry at Ford's number in Ajax."""
    return (
        "".join(f"Remember {entry}." for entry in reversed(entries))
        + "Scene III:a.Ford:Recall I.Ajax:You are the difference between you"
        + " and joy.Are you worse than zero?If not,let us return to scene III."
    )


def walk_play(found: Machine, n: int, kept: Sequence[int], head: str) -> str:
    """Return the walk of ``found``, which reads the inputs in ``kept`` alone."""
    codes, answer = _numbered(found.answers)
    entries = ["joy"] * (2 * len(codes))
    for bit, moves in enumerate(found.moves):
        for state, to in enumerate(moves):
            if to is not None:
                entries[2 * codes[state] + bit] = noun(codes[to])
    return (
        f"{head}Ajax:{LISTEN * kept[0]}You are {noun(len(kept))}."
        + f"Ford:You are {noun(codes[found.start])}."
        + f"Scene II:a.Ajax:Remember you.{_skips(kept)}{LISTEN}"
        + "You are the sum of you and twice I.Ford:"
        + _take(entries)
        + "Recall I.You are the difference between you and joy."
        + "Are you better than zero?If so,let us return to scene II."
        + LISTEN * (n - 1 - kept[-1])
        + f"Ford:{answer}"
    )
