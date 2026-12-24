"""Walk a state machine over the inputs, a lane of commands a state.

The load leaves a 1 before each input on the deque, whose head an empty one
pops as 0.  A lane pops that: a 0 goes to the lane's answer, and after a 1 it
pops the input, stored complemented, and goes to the next state's lane.  Every
lane opens with a pop, so one falls into the lane under it.

Two numbers' bits come in step from a longer load: the first half is loaded
with its 1s behind the inputs, and each input of the second first turns the
next of those to the back, and the 1 after it to be its own.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateToken


def walk(
    found: Machine, n: int, setter: InputSlot, *, halves: bool = False
) -> list[TemplateToken]:
    """Return the shortest program of ``found`` over the state orders tried.

    With ``halves``, ``n`` is even and the machine reads the inputs' halves in
    step, the first half's input first.
    """
    marker: list[TemplateToken] = ["INVERT", "PUSH"]
    load = [*marker, setter] * n
    if halves:
        # The setter finds a 1 in the register and leaves a 0.
        turn = [*marker, "EJECT", "PUSH", "EJECT", "PUSH", setter]
        load = ["INVERT", *[setter, *marker] * (n // 2), *(turn * (n // 2))[1:]]
    # A setter is two commands.
    at = len(load) + n + 1
    bodies = (_lanes(found, order, at) for order in _orders(found))
    return [*load, *min(bodies, key=lambda body: len(" ".join(body)))]


def _orders(found: Machine) -> Iterator[list[int]]:
    """Yield the states by age, by use and chained, the start first.

    A chain goes on to the oldest left that the last one moves to, or of all.
    """
    uses = Counter(to for half in found.moves for to in half)
    rest = [state for state in range(len(found.answers)) if state != found.start]
    by_use = sorted(rest, key=lambda state: -uses[state])
    for order in (rest, rest[::-1], by_use, by_use[::-1]):
        yield [found.start, *order]
        chain, left = [found.start], [*order]
        while left:
            ahead = {half[chain[-1]] for half in found.moves}
            chain.append(next((state for state in left if state in ahead), left[0]))
            left.remove(chain[-1])
        yield chain


def _lanes(found: Machine, order: list[int], at: int) -> list[str]:
    """Return the lanes in ``order`` and the two answers, from command ``at``."""
    lanes: list[list[str | tuple[str, int]]] = []
    for state, after in zip(order, [*order[1:], -1], strict=True):
        zero, one = (half[state] for half in found.moves)
        zero, one = one if zero is None else zero, zero if one is None else one
        answer = ("answer", int(bool(found.answers[state])))
        lane: list[str | tuple[str, int]] = ["EJECT", "INVERT", answer]
        if zero is not None and one is not None:
            # The register holds the input's complement.
            if zero == one == after:
                lane.append("EJECT")
            elif zero == after:
                lane += ["EJECT", "INVERT", ("lane", one)]
            else:
                lane += ["EJECT", ("lane", zero)]
                lane += [] if one == after else ["INVERT", ("lane", one)]
        lanes.append(lane)
    starts = {}
    for state, lane in zip(order, lanes, strict=True):
        starts["lane", state] = at
        at += len(lane)
    # Both come with a 1 in the register; the second runs off the end.
    starts["answer", 1], starts["answer", 0] = at, at + 2
    end = at + 4
    body = [
        part if isinstance(part, str) else f"GOTO {starts[part]}"
        for lane in lanes
        for part in lane
    ]
    return [*body, "PUSH", f"GOTO {end}", "INVERT", "PUSH"]
