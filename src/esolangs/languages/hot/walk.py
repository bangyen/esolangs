"""Walk a state machine over the inputs, one row of reading terms repeated.

State ``j`` of ``k`` is the selector ``λa_1 .. a_k. a_j``, and ``T_j`` is
``AA0 h l``: it reads an input and leaves ``h`` or ``l``, the state a 1 or a 0
goes to.  So ``STEP x = x T_1 .. T_k`` takes a state to the next, and
``N STEP start D_1 .. D_k`` prints the answer of the state left.  The head
reduces the innermost step first, which reads the first input.

Of two numbers, each bit of the first adds to a chain ``f`` of steps the one that
reads the second's bit beside it (:func:`paired_walk`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from functools import cache
from itertools import groupby

from esolangs.generation.machine import machine, paired, ranked

#: The Church successor ``S B``.
_SUCC = "S(S(KS)K)"
_IDENTITY = "0K"


@cache
def numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1: a successor, a product or a square."""
    if count == 1:
        return _IDENTITY
    ways = [f"{_SUCC}({numeral(count - 1)})"]
    for factor in range(2, count):
        if count % factor == 0:
            # S (K a) b f = a (b f).
            ways.append(f"S(K({numeral(factor)}))({numeral(count // factor)})")
        if factor * factor == count:
            ways.append(f"{numeral(2)}({numeral(factor)})")
    return min(ways, key=len)


def _step(terms: Sequence[str]) -> str:
    """Return ``λx. x T_1 .. T_k``."""
    head = "S(" * len(terms) + _IDENTITY
    return head + "".join(f")(K({term}))" for term in terms)


def _reader(low: Sequence[str], high: Sequence[str]) -> str:
    """Return the step that reads a bit to go to a state of ``low`` or ``high``."""
    return _step(
        [
            f"A0A0({one})" if one == zero else f"AA0({one})({zero})"
            for one, zero in zip(high, low, strict=True)
        ]
    )


def paired_walk(
    table: str, n: int, select: Callable[[int, int], str], leaves: Mapping[str, str]
) -> str | None:
    """Return the walk that takes the halves of ``n`` even inputs in step, if any.

    ``N BODY I start D_1 .. D_k``, ``BODY f = AA0 (S (K f) P_1) (S (K f) P_0)``:
    ``P_a`` is the step of a second bit read beside an ``a``, and the first
    bit's runs innermost.
    """
    if (found := paired(table, n)) is None:
        return None
    width = len(found.answers)
    states = [select(width, j) for j in range(width)]
    moves, answers, start = ranked(found, lambda j: len(states[j]))
    low, high = (
        _reader(*([states[to] for to in half] for half in halves))
        for halves in (moves[:2], moves[2:])
    )
    # λf. S (K f) P.
    late = "S(S(KS)K)(K({}))"
    body = f"S(S(K(AA0))({late.format(high)}))({late.format(low)})"
    entries = "".join(f"({leaves[str(int(answer))]})" for answer in answers)
    return f"{numeral(n // 2)}({body})({_IDENTITY})({states[start]}){entries}"


def walked(
    table: str,
    kept: Sequence[int],
    n: int,
    select: Callable[[int, int], str],
    leaves: Mapping[str, str],
) -> str | None:
    """Return the walk of ``table`` over the ``kept`` inputs of ``n``, if any.

    ``select(k, j)`` spells state ``j`` and ``leaves`` print an answer.  Inputs
    before the first kept one are read ahead of the walk, those after the last
    by the leaves, and one between keeps the state.
    """
    if (found := machine(table)) is None:
        return None
    width = len(found.answers)
    states = [select(width, j) for j in range(width)]
    moves, answers, start = ranked(found, lambda j: len(states[j]))
    # A state never left on a bit may go anywhere.
    low, high = ([states[to or 0] for to in half] for half in moves)
    step = _reader(low, high)
    used = [i in kept for i in range(kept[0], kept[-1] + 1)]
    runs = [(on, len(list(run))) for on, run in groupby(used)]
    # Written twice or more, the step is bound once: λt. over the runs.
    bound = len(runs) > 1
    keep = _step([f"A0A0({state})" for state in states]) if bound else ""
    walk = f"({states[start]})"
    if bound:
        walk = f"K{walk}"
        for on, count in runs:
            times = numeral(count)
            # S N w t = N t (w t); S (K c) w t = c (w t).
            walk = f"S({times})({walk})" if on else f"S(K({times}({keep})))({walk})"
        walk = f"{walk}({step})"
    else:
        walk = f"{numeral(runs[0][1])}({step}){walk}"
    late = "A0A0" * (n - 1 - kept[-1])
    entries = "".join(f"({late}{leaves[str(int(bool(answer)))]})" for answer in answers)
    return "A0A0" * kept[0] + walk + entries
