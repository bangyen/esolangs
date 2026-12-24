"""Walk a state machine over the inputs, a block a state and a block an input.

O's price is the state's code, from 2 up, and the state's block sells the bids
left over, down to one at 0, which turns every state's block off.  Then it bids
ten at the code its state goes to on a 0 and one at the code on a 1.  T's next
block sells ``1x`` on O, ten or eleven for the input ``x``, so O's price is the
next state's code.  A state answering 1 bids one more at 1: the last block sells
twelve, down to that bid or to one at 0, and O's price is the answer.

Bids sell from the highest price, so a state's code on a 0 may not be under its
code on a 1.  Where states go round against that, one has a second code and
block above the others.
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import read_at
from esolangs.generation.template import InputSlot
from esolangs.languages.markont.orders import INPUT, order, unread

#: Where a state goes on a 0 and on a 1, None where the inputs are over.
type _Move = tuple[int | None, int | None]


def walk(
    table: str, n: int, used: list[int], steps: list[int]
) -> list[str | InputSlot] | None:
    """Return the program's parts for the inputs ``used``, if a machine is found.

    ``steps`` are their places in the order taken, first to last: T's price names
    the next one's block, so the blocks need not stand in it.
    """
    if (found := machine(read_at(table, [used[at] for at in steps], n))) is None:
        return None
    # A move no row makes goes where the state's other one does.
    moves = [
        (one if zero is None else zero, zero if one is None else one)
        for zero, one in zip(*found.moves, strict=True)
    ]
    states = _ranked(moves)
    prices: dict[int, list[int]] = {}
    for price, state in enumerate(states, 2):
        prices.setdefault(state, []).append(price)
    bids = [_bids(found, prices, moves[state], state) for state in range(len(moves))]

    # A sale at T's bid turns the input's block off, in the fewer blocks.
    sale, shared = order("SELL", "T", 0), len(states) < len(used)
    parts: list[str | InputSlot] = [
        f"when(O>{price - 1}){{{order('SELL', 'O', 0, 3)}{bids[state]}{sale * shared}}}"
        for price, state in reversed([*enumerate(states, 2)])
    ]
    # A state's block sells three bids at most, and the last one twelve.
    stock = 10 ** len(str(3 * len(used) + 12)) - 1
    after = dict(pairwise([*steps, len(used)]))
    for at, input_ in enumerate(used):
        # Slots are filled in order, so an ignored input's stands in its place.
        ignored = range(used[at - 1] + 1 if at else 0, input_)
        parts += [f"when(T<{at + 1}){{", *unread(ignored)]
        if not at:
            parts.append(order("BUY", "O", 0, stock) + bids[found.start])
        parts.append(order("BUY", "T", after[at]) + sale * (not shared))
        parts += ["SELL1", INPUT, "O LIMIT0}"]
    end = len(used) + 1
    last = order("BUY", "T", end) + sale + order("SELL", "O", 0, 12)
    return [*parts, f"when(T<{end}){{", *unread(range(used[-1] + 1, n)), f"{last}}}"]


def _bids(
    found: Machine,
    prices: dict[int, list[int]],
    move: _Move,
    state: int,
) -> str:
    """Return the bids at ``state``'s next codes and for its answer."""
    zero, one = move
    accept = order("BUY", "O", 1) if found.answers[state] else ""
    if zero is None or one is None:
        # The inputs are over: the last block's twelve all sell here.
        return accept and order("BUY", "O", 1, 12)
    low = prices[one][0]
    if zero == one:
        return order("BUY", "O", low, 11) + accept
    high = next(price for price in prices[zero] if price > low)
    return order("BUY", "O", high, 10) + order("BUY", "O", low) + accept


def _ranked(moves: list[_Move]) -> list[int]:
    """Return the states by code, the lowest first, and again those with two.

    A state goes under every state that pairs it with a 0's move.  Where none
    is left that can, the one over the most others takes a second code.
    """
    pairs = {
        (zero, one)
        for zero, one in moves
        if zero is not None and one is not None and zero != one
    }
    ranked: list[int] = []
    twice: list[int] = []
    left = set(range(len(moves)))
    while left:
        over = {one for zero, one in pairs if zero in left and zero not in twice}
        if free := left - over:
            ranked.append(min(free))
            left.remove(ranked[-1])
            continue
        below = [zero for zero, one in pairs if one in left and zero not in twice]
        twice.append(max(sorted({*below} & left), key=below.count))
    return [*reversed(ranked), *twice]
