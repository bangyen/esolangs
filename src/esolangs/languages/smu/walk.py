"""Smu's state-machine walk: each state is a program in a variable.

A state drops its bit, prints nothing and pushes its answer, and the names of its
moves on 0 and on 1, which it binds to ``|`` and ``+``; six skips drop the
byte's other bits.  The walk runs to the input's end, where the bit ``=`` picks
the answer.
"""

from __future__ import annotations

from itertools import count, islice, product

from esolangs.generation.machine import STATES, machine

#: Bind ``+`` and ``|``, the bits, to the values of the two names pushed.
_BIND = "()+(+)=()+(|)="
#: ``n`` binds, then pushes a byte's first run under six skips ``k``; ``v`` and
#: ``w`` are the bits of ``'0'`` and ``'1'``; ``m`` drops the run's bit.
_MACROS = f"k((())=())kn{_BIND}(()+|)kkkkkk()nv(||||++||)vw(+|||++||)wm(())=m"


def _names(states: int) -> list[str]:
    """Return ``states`` variable names, shortest first.

    Two characters or more, so none is a bit's; ``++`` and ``==`` are taken.
    """
    spelled = (
        "".join(chars) for length in count(2) for chars in product("|+=", repeat=length)
    )
    return list(islice((s for s in spelled if s not in ("++", "==")), states))


def walked(table: str) -> str | None:
    """Return the walk to the input's end, if a machine is found.

    A byte's first run is ``()+|``, over the answer's eight bits.  On 0 and 1
    the bit names the next state's text ``=P``: ``|`` splits it, ``=`` prints
    nothing and ``P`` runs next, dropping its bit and that answer, pushing its
    own and binding the bits to its moves.  At the end ``=`` is unset, so ``|``
    only pops: the answer prints and nothing is left to run.
    """
    if (found := machine(table, STATES)) is None:
        return None
    names = _names(len(found.answers))

    def moves(state: int) -> str:
        # A move no row takes stays put.
        targets = (half[state] for half in found.moves)
        return "".join(f"({names[state if to is None else to]})" for to in targets)

    states = "".join(
        f"(=mm{'w' if answer else 'v'}{moves(state)}n)({names[state]})="
        for state, answer in enumerate(found.answers)
    )
    # A blank goes under the first bit, where a state drops the last answer.
    return f"{_MACROS}(==)=()(==)()+{states}{moves(found.start)}{_BIND}()+|"
