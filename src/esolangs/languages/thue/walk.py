"""Walk a state machine over the inputs, two rules a state (generation.machine).

The state is a character, ``M``, an ``S`` an input and ``E``.  ``MS`` becomes the
line read, ``A0`` or ``A1`` the next state and ``M``, and ``AME`` prints ``A``'s
answer.  An ignored input is a ``T``, whose digit goes back to ``M`` beside a
``K``.  Every state has one rule at one position.

Two numbers, the halves of the inputs, may be walked in step instead: ``SU`` a
pair, whose ``S`` reads the first number's bit and holds it as an ``x`` or ``y``
that puts the ``S`` back.  ``R`` returns to the ``Z``, which becomes the start
state, so the second number is read where its bits are walked.
"""

from __future__ import annotations

from string import ascii_letters, punctuation

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import named_orders, read_at

_STATES = "".join(c for c in ascii_letters + punctuation if c not in "MSETIK:=~")
#: The states of the walk in step, which has marks of its own.
_PAIRED = "".join(c for c in _STATES if c not in "xyUFRZ")


def walked(table: str, n: int, used: list[int]) -> str | None:
    """Return the shorter walk, of all inputs or of those ``used``, if any."""
    ways = [range(n)] if len(used) == n else [range(n), used]
    walks = [_walk(read_at(table, [*way], n), n, set(way)) for way in ways]
    walks.append(paired_walk(table, n))
    return min(filter(None, walks), key=len, default=None)


def _walk(table: str, n: int, used: set[int]) -> str | None:
    if (found := machine(table, len(_STATES))) is None:
        return None
    rules = ["MS::=:::"]
    if len(used) < n:
        rules += ["MT::=KI", "I::=:::", "K0::=M", "K1::=M"]
    rules += _moves(found, _STATES)
    queue = "".join("S" if i in used else "T" for i in range(n))
    return "\n".join([*rules, "::=", f"{_STATES[found.start]}M{queue}E"])


def _moves(found: Machine, names: str) -> list[str]:
    """Return the rules of ``found``'s moves and answers, a state a name."""
    rules = []
    for state, *moves, answer in zip(names, *found.moves, found.answers, strict=False):
        rules += [
            f"{state}{b}::={names[to]}M" for b, to in enumerate(moves) if to is not None
        ]
        if answer is not None:
            rules.append(f"{state}ME::=~{int(answer)}")
    return rules


def paired_walk(table: str, n: int) -> str | None:
    """Return the walk taking the inputs' halves in step, if any."""
    if n % 2:
        return None
    _, step, *_ = named_orders(range(n))
    if (found := machine(read_at(table, step, n), len(_PAIRED))) is None:
        return None
    rules = ["MS::=:::", "0U::=xM", "1U::=yM", "MF::=RE", "xR::=Rx", "yR::=Ry"]
    rules += [f"ZR::={_PAIRED[found.start]}M", "Mx::=0S", "My::=1S"]
    rules += _moves(found, _PAIRED)
    return "\n".join([*rules, "::=", f"ZM{'SU' * (n // 2)}F"])
