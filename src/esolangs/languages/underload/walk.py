"""Walk a state machine over the selectors, one step's string repeated.

The selectors lie on the stack, the last input's on top, so the machine reads
the inputs from the last.  State ``s`` is ``s`` copies of ``~!``, above the
selectors left.  A step runs a list of the states' entries with it appended,
under a dummy, which leaves entry ``s`` on top of the ones below it::

    (<entries>())~*^!^

Entry ``s`` drops those and runs ``(B)~(!A)``, where ``B`` pushes the next
state on a 1 and ``A`` on a 0; ``~()~^!^`` then has the selector, above both,
drop one and runs the other.

Two numbers' bits come in step from two lists, each half's selectors as a string
that pushes the list's rest and then its first.  A step runs the lower list,
which leaves its rest on top of the other, the next to be run.
"""

from __future__ import annotations

from esolangs.generation.helpers import copy_chain
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import named_orders, read_at

#: Run the list on top with the string under it appended, and drop the dummy.
_PICK = "~*^!"
#: Run the lower of two lists under the state, which swaps them.
_NEXT = "a(~^)~*^"


def walked(table: str, n: int, kept: list[int]) -> str | None:
    """Return the body after the selectors, or None without a machine."""
    order = list(range(len(kept)))[::-1]
    if (found := machine(read_at(table, order, len(kept)))) is None:
        return None
    states, drops, answers = _states(found)
    step = f"({_step(found, states, drops)})"
    parts, i = [drops[found.start]], n
    while i:
        run = i
        while i and i - 1 in kept:
            i -= 1
        if run > i:
            parts.append(step + copy_chain(run - i, "*") + "^")
        # An ignored selector goes from under the state; the first ones stay.
        while i and i - 1 not in kept:
            i -= 1
            parts.append("~!")
    while parts[-1] == "~!":
        parts.pop()
    return "".join(parts) + answers


def paired(table: str, n: int) -> str | None:
    """Return the body for all ``n`` inputs, an even number, their halves in step."""
    _, order, *_ = named_orders(range(n))
    if (found := machine(read_at(table, order, n))) is None:
        return None
    states, drops, answers = _states(found)
    # Each half's list from its last selector to its first, the second half's
    # kept in the code that builds the first's.
    build = f"()(a~a*){copy_chain(n // 2, '*')}^"
    lists = f"{build}a({build})~*^"
    step = f"({_NEXT}{_step(found, states, drops)}){copy_chain(n, '*')}^"
    return f"{lists}{drops[found.start]}{step}{answers}"


def _states(found: Machine) -> tuple[list[int], dict[int, str], str]:
    """Return the states by use, their drops and what prints a state's answer."""
    # A state's drops are written once a move to it: the likeliest come first.
    moves = [to for row in found.moves for to in (*row, found.start)]
    states = sorted(range(len(found.answers)), key=lambda s: -moves.count(s))
    drops = {state: "(" + "~!" * rank + ")" for rank, state in enumerate(states)}
    answers = "".join(f"({int(bool(found.answers[s]))})" for s in reversed(states))
    return states, drops, f"({answers}()){_PICK}S"


def _step(found: Machine, states: list[int], drops: dict[int, str]) -> str:
    entries = []
    for below, state in enumerate(reversed(states)):
        zero, one = (row[state] for row in found.moves)
        # A move no row makes is left out.
        clear, set_ = ("" if to is None else drops[to] for to in (zero, one))
        entries.append(f"({'!' * below}({set_})~(!{clear}))")
    return f"({''.join(entries)}()){_PICK}^~()~^!^"
