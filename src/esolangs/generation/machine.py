"""Find a small state machine that answers a table one input at a time.

The machine walks the inputs, the same moves at every input, and its last
state is the answer.  A generator that can address a cell by the state and the
input then spends a constant on each input and each state, whatever the table
(Vines n=12 majority: 670 characters against 8,187).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from typing import NamedTuple

from esolangs.generation.projection import named_orders, read_at

#: The most states tried: two moves a state still index a byte.
STATES = 127


class Machine(NamedTuple):
    """The next state by input bit and state, the last states' answers, the start.

    None marks a move or an answer that no row reaches.
    """

    moves: tuple[tuple[int | None, ...], ...]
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


type _Moves = list[list[int | None]]


def _folded(levels: _Levels, states: int) -> _Moves | None:
    """Return the moves of the machine these levels alone allow, or None.

    Each residual, breadth first, joins the first state it folds onto with all
    that follows both; two residuals of one level cannot join.
    """
    base = [0]
    for level in levels:
        base.append(base[-1] + len(level))
    last = 1 + max((max(pair) for pair in levels[-1]), default=0) if levels else 1
    kids: list[tuple[int | None, int | None]] = [
        (base[depth + 1] + zero, base[depth + 1] + one)
        for depth, level in enumerate(levels)
        for zero, one in level
    ]
    kids += [(None, None)] * last
    # The levels a class of joined residuals has one of, as bits.
    held = [1 << depth for depth, level in enumerate(levels) for _ in level]
    held += [1 << len(levels)] * last
    parent = list(range(len(kids)))

    def find(node: int) -> int:
        while parent[node] != node:
            node = parent[node]
        return node

    def join(state: int, node: int) -> bool:
        """Join two classes and what follows them, or change nothing."""
        joined: list[tuple[int, int, int, tuple[int | None, int | None]]] = []
        pending = [(state, node)]
        while pending:
            into, other = map(find, pending.pop())
            if into == other:
                continue
            if held[into] & held[other]:
                for into, other, levels_held, children in reversed(joined):
                    parent[other], held[into] = other, levels_held
                    kids[into] = children
                return False
            joined.append((into, other, held[into], kids[into]))
            parent[other] = into
            held[into] |= held[other]
            (zero, one), (left, right) = kids[into], kids[other]
            pending += [
                (a, b)
                for a, b in ((zero, left), (one, right))
                if a is not None and b is not None
            ]
            kids[into] = left if zero is None else zero, right if one is None else one
        return True

    found = [0]
    # The list grows as it is read.
    for state in found:
        for bit in (0, 1):
            child = kids[find(state)][bit]
            if child is None or find(child) in map(find, found):
                continue
            if not any(join(known, child) for known in found):
                found.append(child)
                if len(found) > states:
                    return None
    number = {find(state): i for i, state in enumerate(found)}
    return [
        [None if to is None else number[find(to)] for to in kids[find(state)]]
        for state in found
    ]


class _Draft:
    """A machine being drawn: a state holds at most one residual of a level."""

    def __init__(self, levels: _Levels, moves: _Moves) -> None:
        self.levels = levels
        self.moves = moves
        self.held: list[dict[int, int]] = [{} for _ in moves]

    def place(self, pending: list[tuple[int, int, int]]) -> bool:
        """Hold each state, level and residual, and what the moves lead to.

        Do nothing where rows clash.
        """
        placed: list[tuple[int, int]] = []
        while pending:
            at, depth, node = pending.pop()
            if (known := self.held[at].get(depth)) is not None:
                if known == node:
                    continue
                for other, level in placed:
                    del self.held[other][level]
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

    def link(self, state: int, bit: int, to: int) -> bool:
        """Move ``state`` to ``to`` on ``bit``, or do nothing where rows clash."""
        self.moves[state][bit] = to
        fits = self.place(
            [
                (to, depth + 1, self.levels[depth][node][bit])
                for depth, node in self.held[state].items()
                if depth < len(self.levels)
            ]
        )
        if not fits:
            self.moves[state][bit] = None
        return fits

    def finish(self, states: int) -> bool:
        """Give each move left the first state that fits, a new one if need be."""
        if not self.place([(0, 0, 0)]):
            return False
        # The list grows as it is read.
        for at, moves in enumerate(self.moves):
            if min(self.held[at], default=len(self.levels)) == len(self.levels):
                continue
            for bit in (0, 1):
                if moves[bit] is not None or any(
                    self.link(at, bit, to) for to in range(len(self.moves))
                ):
                    continue
                if len(self.moves) == states:
                    return False
                self.moves.append([None, None])
                self.held.append({})
                self.link(at, bit, len(self.moves) - 1)
        return True


def machine(table: str, states: int = STATES) -> Machine | None:
    """Return a machine reading the inputs first to last, or None past ``states``.

    The first levels fold into states and the first state that fits takes each
    move left: residuals near the leaves say too little to tell states apart.
    Every number of levels to fold is tried once and the fewest states win.
    First fit alone needs seven for ``a < b`` interleaved, where five do.
    """
    if (found := _levels(table, states)) is None:
        return None
    levels, leaves = found
    best: _Draft | None = None
    for depth in range(len(levels) + 1):
        if (moves := _folded(levels[:depth], states)) is None:
            continue
        draft = _Draft(levels, moves)
        if draft.finish(states) and (
            best is None or len(draft.moves) < len(best.moves)
        ):
            best = draft
    if best is None:
        return None
    answers = [
        None if (leaf := held.get(len(levels))) is None else leaves[leaf]
        for held in best.held
    ]
    zero, one = (tuple(moves[bit] for moves in best.moves) for bit in (0, 1))
    return Machine((zero, one), tuple(answers), 0)


def paired(table: str, n: int) -> Machine | None:
    """Return a machine on two numbers, the halves of ``n`` even inputs.

    Each move takes a bit of either: ``moves[2 * a + b]`` for the first's ``a``.
    """
    _, step, *_ = named_orders(range(n))
    if (found := machine(read_at(table, step, n))) is None:
        return None
    code = {found.start: 0}
    moves: list[list[int | None]] = [[], [], [], []]
    # ``code`` grows as states are first reached.
    states = [found.start]
    for state in states:
        for pair, half in enumerate(moves):
            first, second = found.moves[pair >> 1], found.moves[pair & 1]
            to = None if (mid := first[state]) is None else second[mid]
            if to is not None and to not in code:
                code[to] = len(states)
                states.append(to)
            half.append(None if to is None else code[to])
    answers = tuple(found.answers[state] for state in states)
    return Machine(tuple(map(tuple, moves)), answers, 0)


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


def machines(
    table: str, n: int, states: int = STATES
) -> Iterator[tuple[list[int], Machine]]:
    """Yield the walks a machine answers: the inputs as given, their halves in step.

    Each is walked from both ends: from the last input a sum carries one bit
    in four states, where from the first it takes five.
    """
    for order in named_orders(range(n)):
        if found := machine(read_at(table, order, n), states):
            yield order, found


def pair_moves(table: str, n: int) -> tuple[list[list[int | None]], list[bool]] | None:
    """Return moves on two numbers' bits in step, and the answers, from state 0.

    A state has a move for each of 00, 01, 10 and 11, None where no row makes
    it.  None for an odd ``n`` or past ``STATES``.
    """
    half = n // 2
    order = [i for pair in range(half) for i in (pair, half + pair)]
    if n % 2 or (found := machine(read_at(table, order, n))) is None:
        return None
    number = {found.start: 0}
    states = [found.start]
    moves: list[list[int | None]] = []
    # The list grows as it is read.
    for state in states:
        moves.append([])
        for first in found.moves:
            for second in found.moves:
                to = None if (via := first[state]) is None else second[via]
                if to is not None and to not in number:
                    number[to] = len(states)
                    states.append(to)
                moves[-1].append(None if to is None else number[to])
    return moves, [bool(found.answers[state]) for state in states]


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


def numberings(found: Machine) -> Iterator[Machine]:
    """Yield ``found`` numbered by eight rules, one answer's states all first.

    Within an answer they go by age, by use, or by either backwards.  The best is
    within 4% of the best of every numbering in Caballo and kxgxyo
    (notes/machine-walk3/order.py).
    """
    uses = Counter(to for half in found.moves for to in half if to is not None)
    ages = range(len(found.answers))
    for first in (False, True):
        for by in (ages, [uses[state] for state in ages]):
            for sign in (1, -1):
                order = sorted(
                    ages, key=lambda s: (bool(found.answers[s]) == first, sign * by[s])
                )
                code = {state: at for at, state in enumerate(order)}
                zero, one = (
                    tuple(None if (to := half[s]) is None else code[to] for s in order)
                    for half in found.moves
                )
                answers = tuple(found.answers[s] for s in order)
                yield Machine((zero, one), answers, code[found.start])


class Pairs(NamedTuple):
    """A machine's states between two pairs of inputs, the start first.

    ``moves[first][second]`` holds each state's next one, and a move no row makes
    stays where it is.
    """

    moves: tuple[tuple[tuple[int, ...], ...], ...]
    answers: tuple[bool | None, ...]


def halves_machine(table: str, n: int, states: int = STATES) -> Machine | None:
    """Return ``table``'s machine over two halves' inputs in step, if any."""
    if n % 2 or n < 4:
        return None
    _, order, *_ = named_orders(range(n))
    return machine(read_at(table, order, n), states)


def pairs(found: Machine) -> Pairs:
    """Return ``found`` as a machine that takes two inputs a step."""
    goes = [
        [state if to is None else to for state, to in enumerate(half)]
        for half in found.moves
    ]
    between = [found.start]
    for state in between:
        for first in goes:
            for second in goes:
                if (to := second[first[state]]) not in between:
                    between.append(to)
    moves = tuple(
        tuple(
            tuple(between.index(second[first[state]]) for state in between)
            for second in goes
        )
        for first in goes
    )
    return Pairs(moves, tuple(found.answers[state] for state in between))
