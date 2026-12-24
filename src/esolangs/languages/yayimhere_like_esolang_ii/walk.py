"""Walk a state machine over the inputs, one reading term repeated.

State ``j`` of ``k`` is ``λa_1 .. a_k c. a_j c U`` with ``U`` the other
arguments applied to each other: no combinator drops one, so they join the junk
unevaluated.  ``T_j = λc. c h l`` holds the states a 1 and a 0 go to, and::

    STEP f s J st = st (λch tl. s T_1 .. T_k (ch C G) f J tl)
    G a b u f J tl = f a (b u J) tl

An odd digit swaps ``h`` and ``l`` once, so ``G`` goes on with the state the
input chose.  A Church numeral repeats ``STEP`` over a run of inputs, and an
ignored one takes the lookup's skip.  The last ``f`` gives the state a row of
leaves ``i`` and ``r`` instead, which select the shared output arms.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.machine import Machine, halves_machine, machine, ranked
from esolangs.languages.yayimhere_like_esolang_ii.generator import (
    _B,
    _C,
    _LIST_DONE,
    _SKIP_TERM,
    _app,
    _bound_runs,
    _church,
    _lambda,
    _Term,
    _tokens,
)

_GO = _lambda(
    _app("f", "a", _app("b", "u", "junk"), "tail"), "a", "b", "u", "f", "junk", "tail"
)


def _text(term: _Term) -> str:
    return "".join(_tokens(term))


def _state(width: int, j: int) -> str:
    """Return state ``j`` of ``width`` >= 2, its unused arguments merged in pairs.

    ``C a b c = a c b`` and ``r a b c = b c a`` are the two of width 2.
    ``B B X a b c = X a (b c)`` merges past the one kept and ``B X a b =
    X (a b)`` ahead of it; ``C X a b = X b a`` brings the second to the front.
    """
    if j == width - 1:
        return f"^{_B}" * (j - 1) + "r"
    first = f"^^{_B}{_B}" * (width - 1 - max(j, 1)) + _C
    return first if j == 0 else f"^{_B}" * (j - 1) + f"^{_C}{first}"


def _row(items: Sequence[_Term]) -> _Term:
    """Return ``λs. s x_1 .. x_k``: ``r x f s = f s x``."""
    row: _Term = "i"
    for item in items:
        row = _app("r", item, row)
    return row


def _hold(first: _Term, second: _Term) -> _Term:
    """Return ``λc. c first second``."""
    return _row([first, second])


def _step(low: Sequence[str], high: Sequence[str]) -> _Term:
    """Return ``STEP`` for the states a 0 and a 1 lead each state to."""
    row = _row([_hold(one, zero) for zero, one in zip(low, high, strict=True)])
    go = _app(row, "state", _app("ch", _C, _GO), "f", "junk", "tail")
    return _lambda(
        _app("stream", _lambda(go, "ch", "tail")), "f", "state", "junk", "stream"
    )


def _states(found: Machine) -> tuple[list[str], list[str], _Term, str]:
    """Return where a 0 and a 1 lead each state, their leaves and the start."""
    width = len(found.answers)
    states = [_state(width, j) for j in range(width)]
    moves, answers, start = ranked(found, lambda j: len(states[j]))
    # A state never left on a bit may go anywhere.
    low, high = ([states[to or 0] for to in half] for half in moves)
    leaves = _row([_app("r", "r" if answer else "i", "i") for answer in answers])
    return low, high, leaves, states[start]


#: ``TAIL l = l (C i i)``: a numeral applied to ``i`` is ``i``, which leaves the tail.
_TAIL = _lambda(_app("list", _app(_C, "i", "i")), "list")


def walked_halves(table: str, n: int) -> str | None:
    """Return the walk over two halves in step, if any.

    The input is a lazy list, so the program holds two places in it, half the
    inputs apart, and each step reads at the first and trades them::

        STEP f s J x y = x (λch tl. s T_1 .. T_k (ch C G) f J y tl)

    Going to the second place reads the first half.
    """
    if (found := halves_machine(table, n)) is None:
        return None
    low, high, leaves, start = _states(found)
    row = _row([_hold(one, zero) for zero, one in zip(low, high, strict=True)])
    go = _app(row, "state", _app("ch", _C, _GO), "f", "junk", "y", "tail")
    step = _lambda(_app("x", _lambda(go, "ch", "tail")), "f", "state", "junk", "x", "y")
    # The first place joins the junk.
    done = _app("r", _LIST_DONE[1], leaves, "state", _app("junk", "x"), "y")
    done = _lambda(done, "state", "junk", "x", "y")
    chain = _app(_app(_church(n), step), done, start, "i")
    half = _app(_app(_church(n // 2), _TAIL), "list")
    return _text(_lambda(_app(chain, "list", half), "list"))


def walked(table: str, kept: Sequence[int], n: int) -> str | None:
    """Return the walk of ``table`` over the ``kept`` inputs of ``n``, if any."""
    if (found := machine(table)) is None:
        return None
    low, high, leaves, start = _states(found)
    # _LIST_DONE is T of the arms' reader: r reader i.
    chain: _Term = _app("r", _LIST_DONE[1], leaves)
    runs = [(on, len(list(run))) for on, run in groupby(i in kept for i in range(n))]
    step = _step(low, high)
    if sum(on for on, _ in runs) > 1:
        # The step is written once, however many runs repeat it.
        chain = _app(_bound_runs(runs, chain), step)
    else:
        for on, count in reversed(runs):
            once = step if on else _SKIP_TERM
            chain = _app(once if count == 1 else _app(_church(count), once), chain)
    return _text(_app(chain, start, "i"))
