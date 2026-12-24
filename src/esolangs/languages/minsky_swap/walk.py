"""Walk a state machine over the inputs, one transition for all of them.

The second register holds the state's value and the first is 0 between inputs.
Each input's stage adds 0 or 2 to the state and jumps, on the 0, into one ladder
of ``+`` at a rung of its own, which leaves its place among the inputs.  The
state's cascade then jumps to a ladder that sets the next state, and the place's
cascade goes to the stage of the input read next, wherever that stands, so two
numbers' bits come in step for nothing.  The last input's falls through to a
cascade over the answers.

A state that keeps one answer whatever follows is no state: it is a jump to the
end, or for a 1 to the ``+`` before it.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from itertools import pairwise

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateToken

type _Route = tuple[list[TemplateToken], list[int]]


def walk(
    found: Machine,
    n: int,
    used: Sequence[int],
    values: Callable[[int], list[int]],
    order: Sequence[int],
) -> _Route:
    """Return the shortest commands and jumps of ``found`` over the orders tried.

    ``used`` are the inputs it reads, in ``order`` of their places there, the
    first one first and the last one last.  ``values`` gives that many state values, of
    which no two are 2 apart.
    """
    moves, fixed = _settled(found)
    live = [state for state in range(len(found.answers)) if state not in fixed]
    routes = (
        _draw(
            found,
            moves,
            fixed,
            dict(zip(ranks, values(len(ranks)), strict=True)),
            n,
            used,
            order,
        )
        for ranks in _orders(moves, live)
    )
    return min(routes, key=lambda route: _length(*route))


def _length(tokens: list[TemplateToken], targets: list[int]) -> int:
    return sum(map(len, tokens)) + len(" ".join(map(str, targets)))


def _settled(found: Machine) -> tuple[list[tuple[int, int]], dict[int, int]]:
    """Return every state's moves, and the states whose answer never changes."""
    moves = []
    for state, pair in enumerate(zip(*found.moves, strict=True)):
        # A move no row makes goes where the state's other one does.
        made = [to for to in pair if to is not None] or [state]
        moves.append((made[0], made[-1]))
    fixed = {}
    for state, answer in enumerate(found.answers):
        reach = [state]
        for at in reach:
            reach += [to for to in dict.fromkeys(moves[at]) if to not in reach]
        if len({bool(found.answers[at]) for at in reach}) == 1:
            fixed[state] = int(bool(answer))
    return moves, fixed


def _orders(moves: list[tuple[int, int]], live: list[int]) -> Iterator[list[int]]:
    """Yield the states by age and by use, each both ways."""
    uses = Counter(to for pair in moves for to in pair)
    for order in (live, sorted(live, key=lambda state: -uses[state])):
        yield order
        yield order[::-1]


def _draw(
    found: Machine,
    moves: list[tuple[int, int]],
    fixed: dict[int, int],
    value: dict[int, int],
    n: int,
    used: Sequence[int],
    order: Sequence[int],
) -> _Route:
    """Return the commands and jumps with each state at its ``value``."""
    run = InputSlot(2)
    rounds = len(used)
    tokens: list[TemplateToken] = []
    #: Each jump by name until every place is known.
    jumps: list[tuple[str, int]] = []
    places: dict[tuple[str, int], int] = {}
    pos = 0

    def put(*parts: TemplateToken) -> None:
        nonlocal pos
        for part in parts:
            if len(part):
                tokens.append(part)
                pos += len(part)

    def jump(*names: tuple[str, int]) -> None:
        put("~" * len(names))
        jumps.extend(names)

    if used[0]:
        # The first register is 0.
        jump(("stage", 0))
        put(*[run] * used[0])
    for at, input_ in enumerate(used):
        places["stage", at] = pos + 1
        put("*", "+" * value[found.start] if not at else "", run, "*")
        if at < rounds - 1:
            jump(("rung", at))
            # Nothing gets here, so an ignored input's run is dead.
            put(*[run] * (used[at + 1] - input_ - 1))
    # The last stage falls onto the ladder's head: a + for each before it.
    for at in range(rounds - 1):
        places["rung", at] = pos + rounds - at
    put("+" * (rounds - 1), "*")
    # The state's cascade, whose top sum may fall into the ladder's head.
    sums = {
        value[state] + 2 * bit: _name(moves[state][bit], fixed)
        for state in value
        for bit in (0, 1)
    }
    ranks = sorted(value, key=value.__getitem__, reverse=True)
    top = max(sums)
    falls = sums[top] == ("state", ranks[0])
    jump(*(sums.get(at, ("end", 0)) for at in range(top + (not falls))))
    for state, below in zip(
        ranks, [*(value[state] for state in ranks[1:]), 0], strict=True
    ):
        places["state", state] = pos + 1
        put("+" * (value[state] - below))
    put("*")
    after = dict(pairwise(order))
    jump(*(("stage", after[at]) for at in range(rounds - 1)))
    put("*")
    answers = {
        value[state]: ("end", int(bool(found.answers[state]))) for state in value
    }
    jump(*(answers.get(at, ("end", 0)) for at in range(max(answers) + 1)))
    put(*[run] * (n - used[-1] - 1))
    put("+")
    places["end", 1], places["end", 0] = pos, pos + 1
    return tokens, [places[name] for name in jumps]


def _name(state: int, fixed: dict[int, int]) -> tuple[str, int]:
    return ("end", fixed[state]) if state in fixed else ("state", state)
