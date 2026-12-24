"""Find a small state machine that answers a table one input at a time.

The machine walks the inputs in some order, the same transitions at every
input, and its last state is the answer.  A state is one hex digit, and code
15 stays free, so a machine has at most :data:`STATES` states.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import NamedTuple

from esolangs.generation.projection import read_at

STATES = 15


class Machine(NamedTuple):
    """The next state by input bit and state, the last states' answers, the start.

    None marks a move or an answer that no row reaches.
    """

    moves: tuple[tuple[int | None, ...], tuple[int | None, ...]]
    answers: tuple[bool | None, ...]
    start: int


#: The children by input bit of each level's distinct residuals, root first.
type _Levels = list[list[tuple[int, int]]]


def _levels(table: str) -> tuple[_Levels, list[bool]] | None:
    """Return the levels and the leaves' answers, or None where one is too wide.

    Residuals that differ after equally many inputs need different states.
    """
    levels: _Levels = []
    level = [table]
    while len(level[0]) > 1:
        half = len(level[0]) // 2
        ids: dict[str, int] = {}
        levels.append(
            [
                (ids.setdefault(t[:half], len(ids)), ids.setdefault(t[half:], len(ids)))
                for t in level
            ]
        )
        if len(ids) > STATES:
            return None
        level = list(ids)
    return levels, [text == "1" for text in level]


class _Draft:
    """A machine being drawn: a state holds at most one residual of a level."""

    def __init__(self, levels: _Levels) -> None:
        self.levels = levels
        self.moves: list[list[int | None]] = []
        self.held: list[dict[int, int]] = []

    def add(self) -> int:
        """Return a new state, which moves nowhere yet."""
        self.moves.append([None, None])
        self.held.append({})
        return len(self.moves) - 1

    def link(self, state: int, bit: int, to: int) -> bool:
        """Move ``state`` to ``to`` on ``bit``, or do nothing where rows clash."""
        self.moves[state][bit] = to
        pending = [
            (to, depth + 1, self.levels[depth][node][bit])
            for depth, node in self.held[state].items()
            if depth < len(self.levels)
        ]
        placed: list[tuple[int, int]] = []
        while pending:
            at, depth, node = pending.pop()
            if (known := self.held[at].get(depth)) is not None:
                if known == node:
                    continue
                for other, level in placed:
                    del self.held[other][level]
                self.moves[state][bit] = None
                return False
            self.held[at][depth] = node
            placed.append((at, depth))
            if depth < len(self.levels):
                pending += [
                    (after, depth + 1, child)
                    for after, child in zip(
                        self.moves[at], self.levels[depth][node], strict=True
                    )
                    if after is not None
                ]
        return True


def machine(table: str) -> Machine | None:
    """Return a machine reading the inputs first to last, or None past the states.

    States are met breadth first; each move goes to the first state where no
    two rows with different futures meet, a new one if need be.
    """
    if (found := _levels(table)) is None:
        return None
    levels, leaves = found
    draft = _Draft(levels)
    draft.held[draft.add()][0] = 0
    at = 0
    while at < len(draft.moves):
        if min(draft.held[at]) < len(levels):
            for bit in (0, 1):
                if any(draft.link(at, bit, to) for to in range(len(draft.moves))):
                    continue
                if len(draft.moves) == STATES:
                    return None
                draft.link(at, bit, draft.add())
        at += 1
    answers = [
        None if (leaf := held.get(len(levels))) is None else leaves[leaf]
        for held in draft.held
    ]
    return _coded(draft.moves, answers)


def _coded(moves: list[list[int | None]], answers: list[bool | None]) -> Machine:
    """Number the states so that the fewest vines write the moves.

    A move to state 0 writes nothing, and one vine writes state ``s``'s move
    on 0 and ``s - 1``'s on 1 where they agree (:func:`writes`).
    """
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
        coded = tuple(answers[state] for state in order)
        options.append(Machine((zero, one), coded, code[0]))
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


def machines(table: str, n: int) -> Iterator[tuple[list[int], Machine]]:
    """Yield the walks a machine answers: the inputs as given, their halves in step.

    In step, two numbers compare or add bit by bit.  Each is walked from both
    ends: from the last input a sum carries one bit, where from the first a
    state would hold every sum a later carry can still change.
    """
    plain, half = list(range(n)), (n + 1) // 2
    step = sorted(plain, key=lambda i: (i % half, i))
    for order in (plain, step, plain[::-1], step[::-1]):
        if found := machine(read_at(table, order, n)):
            yield order, found
