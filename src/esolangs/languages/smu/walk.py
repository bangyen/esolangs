"""Smu's state-machine walk: each state is a program in a variable.

``++`` holds the state's name.  The first of an input byte's eight runs
keeps its bit in ``==`` and pushes six skips and the named program, which the
second runs: it drops that run's bit, binds the names of its moves on 0 and
on 1 to ``|`` and ``+`` and its answer to ``=``, and the kept bit picks the
next name.  A stage is one macro letter an input, the same whatever the
state.  The last essential input's stage runs that state's program twice,
once to move and once to bind the answer, then prints ``=``: no run reads
past the last byte.  An ignored input's stage drops its byte.
"""

from __future__ import annotations

from itertools import count, islice, product

from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import essential_inputs, read_at

#: What a state costs, about: a machine past the length to beat is not sought.
_STATE_CHARS = 16
#: Drop the run's bit, naming it ``()``.
_DROP = "(())="
#: Push the program ``++`` names.
_FETCH = "(++)()+()+"
#: The stages: what each does with the bit, and after.  The last pushes three
#: skips, a print of ``=`` and a second fetch, in the order they run backwards.
_STEP = ("(==)=", f"kkkkkk{_FETCH}()")
_LAST = ("(==)=", f"kkk(m(=)()+)(m{_FETCH}()){_FETCH}()")
_IGNORED = ("m", "kkkkkkk()")
#: ``v``/``w`` are the bits of ``'0'``/``'1'``; ``n`` moves; ``j`` and ``i``
#: are stages pushed for later.  A macro follows those naming it.
_MACROS = (
    ("n", "(=)=(+)=(|)=(==)()+()+(++)=()"),
    ("j", f"({''.join(_STEP)})"),
    ("i", f"({''.join(_IGNORED)})"),
    ("v", "(||||++||)"),
    ("w", "(+|||++||)"),
    ("m", "(())="),
    ("k", "((())=())"),
)


def _defined(body: str) -> str:
    """Return ``body`` after the macros that pay for their definitions."""
    heads = ""
    for name, text in _MACROS:
        uses = (heads + body).count(name)
        if uses * (len(text) - 1) > len(text) + 2:
            heads = name + text + name + heads
        else:
            heads, body = heads.replace(name, text), body.replace(name, text)
    return heads + body


def _names(states: int) -> list[str]:
    """Return ``states`` variable names, shortest first.

    Two characters or more, so none is a bit's; ``++`` and ``==`` are taken.
    """
    spelled = (
        "".join(chars) for length in count(2) for chars in product("|+=", repeat=length)
    )
    return list(islice((s for s in spelled if s not in ("++", "==")), states))


def walked(table: str, n: int, beat: int) -> str | None:
    """Return the walk, or None with no inputs or past ``beat`` characters."""
    used = essential_inputs(table, n)
    limit = min(STATES, beat // _STATE_CHARS)
    if not used or not limit:
        return None
    found = machine(read_at(table, used, n), limit)
    if found is None:
        return None
    names = _names(len(found.answers))
    states = []
    for state, (zero, one, answer) in enumerate(
        zip(*found.moves, found.answers, strict=True)
    ):
        # A move no row takes stays put.
        moves = "".join(f"({names[state if to is None else to]})" for to in (zero, one))
        states.append(f"(m{moves}{'w' if answer else 'v'}n)({names[state]})=")
    stages = [_STEP if i in used else _IGNORED for i in range(n)]
    stages[used[-1]] = _LAST
    later = "".join(
        "j" if stage is _STEP else "i" if stage is _IGNORED else f"({''.join(stage)})"
        for stage in reversed(stages[1:])
    )
    keep, rest = stages[0]
    start = f"({names[found.start]})(++)="
    # The first byte's bit is taken before anything is pushed over it.
    return _defined(f"{keep}{''.join(states)}{start}{later}{rest}")
