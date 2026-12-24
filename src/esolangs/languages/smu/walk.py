"""Smu's state-machine walk: each state is a program in a variable.

``++`` holds the state's name.  The first of an input byte's eight runs
keeps its bit in ``==`` and pushes six skips and the named program, which the
second runs: it drops that run's bit, binds the names of its moves on 0 and
on 1 to ``|`` and ``+`` and its answer to ``=``, and the kept bit picks the
next name.  A stage is one macro letter an input, the same whatever the
state.  An essential last input's stage runs that state's program twice,
once to move and once to bind the answer, then prints ``=``: no run reads
past the last byte.  An ignored input's stage drops its byte, and a last one
prints the answer.

:func:`looped` has no stages: it runs to the input's end, where the bit ``=``
picks the answer.  Shorter wherever every input matters (181 of 181 machines).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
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
#: An ignored last byte: bind the state's answer, then print it.
_LAST_IGNORED = ("m", f"kkkkk(m(=)()+){_FETCH}()")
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
#: Bind ``+`` and ``|``, the bits, to the values of the two names pushed.
_BIND = "()+(+)=()+(|)="
#: The loop's: ``n`` binds, then pushes a byte's first run under six skips.
_LOOP_MACROS = (("n", f"{_BIND}(()+|)kkkkkk()"), ("b", _BIND), *_MACROS[3:])


def _defined(body: str, macros: Iterable[tuple[str, str]] = _MACROS) -> str:
    """Return ``body`` after the macros that pay for their definitions."""
    heads = ""
    for name, text in macros:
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
    # No answer prints before the last byte is read, ignored or not.
    stages[-1] = _LAST if used[-1] == n - 1 else _LAST_IGNORED
    later = "".join(
        "j" if stage is _STEP else "i" if stage is _IGNORED else f"({''.join(stage)})"
        for stage in reversed(stages[1:])
    )
    keep, rest = stages[0]
    start = f"({names[found.start]})(++)="
    # The first byte's bit is taken before anything is pushed over it.
    return _defined(f"{keep}{''.join(states)}{start}{later}{rest}")


def looped(table: str, beat: int) -> str | None:
    """Return the walk to the input's end, or None past ``beat`` characters.

    A byte's first run is ``()+|``, over the answer's eight bits.  On 0 and 1
    the bit names the next state's text ``=P``: ``|`` splits it, ``=`` prints
    nothing and ``P`` runs next, dropping its bit and that answer, pushing its
    own and binding the bits to its moves.  At the end ``=`` is unset, so ``|``
    only pops: the answer prints and nothing is left to run.
    """
    limit = min(STATES, beat // _STATE_CHARS)
    found = machine(table, limit) if limit else None
    if found is None:
        return None
    uses = Counter(to for half in found.moves for to in half)
    order = sorted(range(len(found.answers)), key=lambda state: -uses[state])
    names = dict(zip(order, _names(len(order)), strict=True))

    def moves(state: int) -> str:
        # A move no row takes stays put.
        targets = (half[state] for half in found.moves)
        return "".join(f"({names[state if to is None else to]})" for to in targets)

    states = "".join(
        f"(=mm{'w' if answer else 'v'}{moves(state)}n)({names[state]})="
        for state, answer in enumerate(found.answers)
    )
    # A blank goes under the first bit, where a state drops the last answer.
    return _defined(f"(==)=()(==)()+{states}{moves(found.start)}b()+|", _LOOP_MACROS)
