"""Shakespeare Boolean program generator: the table on a stack.

Ford recalls the table's entries, pushed last row first, while Ajax counts the
row down.  The shortest of that and three more plays ships: words of four rows
or six on the stack (``stored.py``), and a scene for every input, or for every pair
of two numbers' bits in step, that walks a state machine (``walk.py``).

No space follows a full stop, and the cast take the shortest names.

Size:
    n=10 random 1847: 5,021 chars, n=12 random 1847: 14,360 chars.
    O(T) characters: a word of six rows takes at most 136; n=4 parity: 564 chars.
"""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine, paired
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.shakespeare.stored import LISTEN, PRIMES, reads, stored_play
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
        noun = "joy" if answer == "1" else "zero"
        return f"{_HEAD}Ajax:{LISTEN * n}You are {noun}.Open your heart."
    plays = []
    # With every input read, equal rows can make fewer words or a smaller machine.
    # A random table of seven inputs, one ignored: 1,493 chars, or 1,336 reading it.
    for kept in (essential_inputs(truth_table, n), list(range(n))):
        table = read_at(truth_table, kept, n)
        used = [position in kept for position in range(n)]
        plays.append(_recalled(table, used))
        plays += [stored_play(table, used, _cast_pool(), size) for size in PRIMES]
        if (found := machine(table)) is not None:
            plays.append(walk_play(found, n, kept, _HEAD))
    if (found := paired(truth_table, n)) is not None:
        plays.append(halves_play(found, n, _HEAD))
    return min(plays, key=len)


def _recalled(table: str, used: list[bool]) -> str:
    """Return the play that recalls an entry a row; ``used`` marks the kept inputs."""
    nouns = {"0": "zero", "1": "joy"}
    return (
        f"{_HEAD}Ajax:"
        + "".join(f"Remember {nouns[answer]}." for answer in reversed(table))
        + reads(used)
        + "Ford:You are as good as I.Scene II:a.Ajax:Recall a."
        "Am I as good as zero?If so,let us proceed to scene III."
        "Ford:You are the difference between you and joy."
        "Let us proceed to scene II.Scene III:a.Ajax:Open your heart."
    )


def shakespeare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return shakespeare(request.table)
