"""Find a small state machine that answers a table one input at a time.

The machine walks the inputs, the same moves at every input, and its last
state is the answer.  A generator that can address a cell by the state and the
input then spends a constant on each input and each state, whatever the table
(Vines n=12 majority: 695 characters against 8,187).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from typing import NamedTuple

from esolangs.generation.projection import named_orders, read_at

#: The most states tried: a hex digit's values but one.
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


def _levels(table: str, states: int) -> tuple[_Levels, list[bool]] | None:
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
        if len(ids) > states:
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


def machine(table: str, states: int = STATES) -> Machine | None:
    """Return a machine reading the inputs first to last, or None past ``states``.

    States are met breadth first; each move goes to the first state where no
    two rows with different futures meet, a new one if need be.
    """
    if (found := _levels(table, states)) is None:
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
                if len(draft.moves) == states:
                    return None
                draft.link(at, bit, draft.add())
        at += 1
    answers = [
        None if (leaf := held.get(len(levels))) is None else leaves[leaf]
        for held in draft.held
    ]
    zero, one = (tuple(moves[bit] for moves in draft.moves) for bit in (0, 1))
    return Machine((zero, one), tuple(answers), 0)


def ranked(
    found: Machine, cost: Callable[[int], int]
) -> tuple[list[list[int]], list[bool], int]:
    """Return ``found``'s moves, answers and start, the states renumbered.

    The state most moves reach takes the number that ``cost`` prices least, and
    a move or an answer that no row reaches takes that state or a 0.
    """
    states = range(len(found.answers))
    uses = Counter(to for half in found.moves for to in half if to is not None)
    uses[found.start] += 1
    used = sorted(states, key=lambda state: -uses[state])
    code = dict(zip(used, sorted(states, key=cost), strict=True))
    old = sorted(states, key=code.__getitem__)
    moves = [
        [code[used[0] if (to := half[state]) is None else to] for state in old]
        for half in found.moves
    ]
    return moves, [bool(found.answers[state]) for state in old], code[found.start]


def machines(table: str, n: int) -> Iterator[tuple[list[int], Machine]]:
    """Yield the walks a machine answers: the inputs as given, their halves in step.

    Each is walked from both ends: from the last input a sum carries one bit,
    where from the first a state would hold every sum a later carry can still
    change.
    """
    for order in named_orders(range(n)):
        if found := machine(read_at(table, order, n)):
            yield order, found


def state_cells(found: Machine, first: int, shift: int = 0) -> str:
    """Return three cells a state: its moves on 0 and on 1, and its answer.

    State ``s`` starts at column ``first + 3 * s`` and is the character whose
    code is that column less ``shift``, so a read one leaves an address.
    """
    cells = []
    for *moves, answer in zip(*found.moves, found.answers, strict=True):
        cells += [" " if to is None else chr(first + 3 * to - shift) for to in moves]
        cells.append(" " if answer is None else "01"[answer])
    return "".join(cells).rstrip()
