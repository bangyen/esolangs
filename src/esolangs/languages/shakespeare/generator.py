"""Shakespeare Boolean program generator: the table on a stack.

Ford recalls the table's entries, pushed last row first, while Ajax counts the
row down.  The shortest of that and four more plays ships: words of four rows
or six on the stack (``stored.py``), and a scene for every input, or for every pair
of two numbers' bits in step, that walks a state machine (``walk.py``).

No space follows a full stop, and the cast take the shortest names.  Every
sentence is one spl2c 1.2.1's grammar accepts: a constant has its article
(``a joy``), and a value set that is not a constant follows ``as big as``.

Size:
    n=10 random 1847: 5,204 chars, n=12 random 1847: 15,060 chars.
    O(T) characters: a word of six rows takes at most 148; n=4 parity: 568 chars.
"""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine, paired
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.shakespeare.stored import (
    DECREMENT,
    LISTEN,
    PRIMES,
    noun,
    reads,
    stored_play,
    you,
)
from esolangs.languages.shakespeare.walk import halves_play, walk_play
from esolangs.runtime._program import Program

_HEAD = "T.Ajax,a.Ford,a.Act I:a.Scene I:a.[Enter Ajax and Ford]"


@cache
def _cast_pool() -> tuple[str, ...]:
    """Return the Shakespeare character names, shortest first."""
    words = tomllib.loads((Path(__file__).with_name("words.toml")).read_text())
    return tuple(
        " ".join(word.capitalize() for word in name.split())
        for name in sorted(words["character"], key=lambda s: (len(s), s))
    )


def shakespeare(truth_table: str) -> str:
    """Build a Shakespeare program printing ``truth_table[row]`` for the inputs.

    A constant table reads every input into Ford and prints its bit.
    """
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        return f"{_HEAD}Ajax:{LISTEN * n}{you(noun(int(answer)))}.Open your heart."
    plays = []
    # Equal rows can make fewer words or a smaller machine: a random table of seven
    # inputs, one ignored, takes 1,493 chars without it and 1,336 with it.
    for kept in readings(truth_table, n):
        table = read_at(truth_table, kept, n)
        used = [position in kept for position in range(n)]
        plays.append(_recalled(table, used))
        plays += [stored_play(table, used, _cast_pool(), size) for size in PRIMES]
        if (found := machine(table)) is not None:
            plays.append(walk_play(found, n, kept, _HEAD))
    if (found := paired(truth_table, n)) is not None:
        plays.append(halves_play(found, n, _HEAD))
    return min(plays, key=len)


#: Ford is 0 and Ajax set to 1 before the inputs, so an entry is pushed by name:
#: ``Remember you.`` and ``Remember me.`` against ``zero`` and ``a joy``.
_PUSHES = ("Ford:You joy.", {"0": "Remember you.", "1": "Remember me."})


def _recalled(table: str, used: list[bool]) -> str:
    """Return the play that recalls an entry a row; ``used`` marks the kept inputs."""
    setup, pushes = _PUSHES
    return (
        f"{_HEAD}{setup}Ajax:"
        + "".join(pushes[answer] for answer in reversed(table))
        + reads(used)
        + "Ford:You are as good as I.Scene II:a.Ajax:Recall a."
        "Am I as good as zero?If so,let us proceed to scene III."
        f"Ford:{DECREMENT}"
        "Let us proceed to scene II.Scene III:a.Ajax:Open your heart."
    )


def shakespeare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return shakespeare(request.table)
