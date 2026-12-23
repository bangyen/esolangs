"""Number a state machine's states so that few vines write its moves."""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.machine import Machine


def coded(found: Machine) -> Machine:
    """Number the states so that the fewest vines write the moves.

    A move to state 0 writes nothing, and one vine writes state ``s``'s move
    on 0 and ``s - 1``'s on 1 where they agree (:func:`writes`).
    """
    moves = list(zip(*found.moves, strict=True))
    options = []
    for first in range(len(moves)):
        order = [first]
        left = [state for state in range(len(moves)) if state != first]
        while left:
            wanted = moves[order[-1]][1]
            follow = (s for s in left if wanted is not None and moves[s][0] == wanted)
            order.append(next(follow, left[0]))
            left.remove(order[-1])
        code = {state: i for i, state in enumerate(order)}
        zero, one = (
            tuple(None if (to := moves[s][bit]) is None else code[to] for s in order)
            for bit in (0, 1)
        )
        answers = tuple(found.answers[state] for state in order)
        options.append(Machine((zero, one), answers, code[found.start]))
    return min(options, key=lambda option: len(list(writes(option))))


def writes(found: Machine) -> Iterator[tuple[int, int, bool, bool]]:
    """Yield (value, state, on 0, on 1): the cells one vine writes ``value`` to.

    They are ``state``'s move on 0 and the move on 1 of the state before it,
    whose cell is one lower.
    """
    zero, one = found.moves
    for state in range(len(zero) + 1):
        here = zero[state] if state < len(zero) else None
        below = one[state - 1] if state else None
        if here and here == below:
            yield here, state, True, True
            continue
        if here:
            yield here, state, True, False
        if below:
            yield below, state, False, True
