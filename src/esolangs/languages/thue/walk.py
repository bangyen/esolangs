"""Walk a state machine over the inputs, two rules a state (generation.machine).

The state is a character, ``M``, an ``S`` an input and ``E``.  ``MS`` becomes the
line read, ``A0`` or ``A1`` the next state and ``M``, and ``AME`` prints ``A``'s
answer.  An ignored input is a ``T``, whose digit goes back to ``M`` beside a
``K``.  Every state has one rule at one position.
"""

from __future__ import annotations

from string import ascii_letters, punctuation

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import read_at

_STATES = "".join(c for c in ascii_letters + punctuation if c not in "MSETIK:=~")


def walked(table: str, n: int, used: list[int]) -> str | None:
    """Return the shorter walk, of all inputs or of those ``used``, if any."""
    ways = [range(n)] if len(used) == n else [range(n), used]
    walks = [_walk(read_at(table, [*way], n), n, set(way)) for way in ways]
    return min(filter(None, walks), key=len, default=None)


def _walk(table: str, n: int, used: set[int]) -> str | None:
    if (found := machine(table, len(_STATES))) is None:
        return None
    rules = ["MS::=:::"]
    if len(used) < n:
        rules += ["MT::=KI", "I::=:::", "K0::=M", "K1::=M"]
    rules += _moves(found)
    queue = "".join("S" if i in used else "T" for i in range(n))
    return "\n".join([*rules, "::=", f"{_STATES[found.start]}M{queue}E"])


def _moves(found: Machine) -> list[str]:
    """Return the rules of ``found``'s moves and answers."""
    rules = []
    for state, *moves, answer in zip(
        _STATES, *found.moves, found.answers, strict=False
    ):
        rules += [
            f"{state}{b}::={_STATES[to]}M"
            for b, to in enumerate(moves)
            if to is not None
        ]
        if answer is not None:
            rules.append(f"{state}ME::=~{int(answer)}")
    return rules
